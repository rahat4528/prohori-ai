"""
Prohori AI - LAN & Wi-Fi Network Asset Discovery Engine
Provides real-time discovery of live physical & virtual devices on the local subnet (ARP / TCP-UDP probes),
resolves MAC OUI hardware manufacturers offline (air-gapped), detects default gateways,
and correlates LAN assets with active operator web console sessions.
"""

import asyncio
import ipaddress
import logging
import os
import re
import socket
import struct
import subprocess
import sys
import urllib.parse
import urllib.request
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

_REPO_ROOT = Path(__file__).resolve().parent.parent.parent
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

_kb_cve_matcher: Any = None
try:
    from sensors.discovery.cve_matcher import cve_matcher as _kb_cve_matcher
except ImportError:
    _kb_cve_matcher = None

logger = logging.getLogger("prohori.discovery.network")

# Non-invasive LAN port & security posture catalog:
# (service_name, exposure_severity, base_points, risk_reason_en, risk_reason_bn, reference_id, remediation_en, remediation_bn)
PORT_SECURITY_PROFILES: dict[int, tuple[str, str, int, str, str, str, str, str]] = {
    23: (
        "telnet",
        "critical",
        40,
        "Old unencrypted login (Telnet) is open — anyone on Wi-Fi could read passwords",
        "পুরোনো এনক্রিপ্টবিহীন লগইন (টেলনেট) খোলা — ওয়াই-ফাইয়ে অন্য কেউ পাসওয়ার্ড দেখে ফেলতে পারে",
        "CWE-319",
        "Turn off Telnet in device settings and use secure encrypted SSH instead.",
        "ডিভাইসের সেটিংস থেকে টেলনেট বন্ধ করুন এবং নিরাপদ এনক্রিপ্টেড SSH ব্যবহার করুন।",
    ),
    21: (
        "ftp",
        "high",
        25,
        "Unsafe file transfer (FTP) is open — files and passwords travel unprotected",
        "অনিরাপদ ফাইল আদান-প্রদান (FTP) খোলা — ফাইল ও পাসওয়ার্ড সুরক্ষা ছাড়াই যায়",
        "CWE-319",
        "Turn off FTP in settings if not needed, or switch to encrypted SFTP.",
        "প্রয়োজন না হলে FTP বন্ধ করুন অথবা নিরাপদ SFTP ব্যবহার করুন।",
    ),
    445: (
        "smb",
        "high",
        25,
        "Windows File Sharing (port 445) is open on Wi-Fi — attackers and ransomware use this to spread",
        "উইন্ডোজ ফাইল শেয়ারিং (পোর্ট ৪৪৫) খোলা রয়েছে — হ্যাকার ও র‍্যানসমওয়্যার ছড়ানোর অন্যতম পথ",
        "T1021.002",
        "Turn off File Sharing on public/shared Wi-Fi, or block port 445 in Windows Firewall.",
        "শেয়ার্ড ওয়াই-ফাইয়ে ফাইল শেয়ারিং বন্ধ করুন অথবা উইন্ডোজ ফায়ারওয়ালে পোর্ট ৪৪৫ ব্লক করুন।",
    ),
    139: (
        "netbios-ssn",
        "medium",
        18,
        "Old Windows folder sharing (NetBIOS) is open to other devices nearby",
        "পুরোনো উইন্ডোজ ফোল্ডার শেয়ারিং (NetBIOS) নেটওয়ার্কে খোলা রয়েছে",
        "T1021.002",
        "Turn off NetBIOS sharing unless an older printer or shared drive requires it.",
        "পুরোনো প্রিন্টার বা শেয়ার্ড ড্রাইভ না লাগলে NetBIOS শেয়ারিং বন্ধ রাখুন।",
    ),
    135: (
        "msrpc",
        "medium",
        14,
        "Windows background remote service (RPC) is reachable from your Wi-Fi",
        "উইন্ডোজের ব্যাকগ্রাউন্ড রিমোট সেবা (RPC) ওয়াই-ফাই থেকে পাওয়া যাচ্ছে",
        "T1021",
        "Keep Windows Firewall turned ON for Wi-Fi networks to block unwanted access.",
        "অপ্রয়োজনীয় সংযোগ ঠেকাতে ওয়াই-ফাইয়ের জন্য উইন্ডোজ ফায়ারওয়াল চালু রাখুন।",
    ),
    3389: (
        "rdp",
        "high",
        30,
        "Remote Desktop (RDP) is open — hackers frequently try password guessing to take over PCs",
        "রিমোট ডেস্কটপ (RDP) খোলা — হ্যাকাররা পাসওয়ার্ড অনুমান করে পিসির নিয়ন্ত্রণ নিতে পারে",
        "T1021.001",
        "Turn off Remote Desktop when unused, or require a strong password and VPN.",
        "প্রয়োজন না হলে রিমোট ডেস্কটপ বন্ধ করুন, অথবা শক্তিশালী পাসওয়ার্ড ও VPN ব্যবহার করুন।",
    ),
    5900: (
        "vnc",
        "high",
        25,
        "Screen sharing (VNC) is open — someone on Wi-Fi could try viewing or controlling this screen",
        "স্ক্রিন শেয়ারিং (VNC) খোলা — একই নেটওয়ার্ক থেকে কেউ স্ক্রিন দেখার চেষ্টা করতে পারে",
        "T1021.005",
        "Turn off screen sharing when finished or protect it with a strong password.",
        "কাজ শেষে স্ক্রিন শেয়ারিং বন্ধ করুন অথবা শক্তিশালী পাসওয়ার্ড দিন।",
    ),
    6379: (
        "redis",
        "high",
        30,
        "Data cache service (Redis) is open on Wi-Fi — unprotected instances let anyone read or erase data",
        "Redis ডাটা সার্ভিস ওয়াই-ফাইয়ে খোলা — পাসওয়ার্ড না থাকলে যে কেউ ডাটা দেখতে বা মুছতে পারে",
        "T1190",
        "Set a strong password in Redis and limit access to this device only (127.0.0.1).",
        "Redis-এ শক্তিশালী পাসওয়ার্ড দিন এবং কেবল এই ডিভাইস (127.0.0.1) থেকে ব্যবহার সীমিত করুন।",
    ),
    3306: (
        "mysql",
        "high",
        25,
        "MySQL database is open on Wi-Fi — attackers scan for databases to steal stored records",
        "MySQL ডাটাবেজ ওয়াই-ফাইয়ে খোলা — হ্যাকাররা তথ্য চুরির জন্য খোলা ডাটাবেজ খোঁজে",
        "T1190",
        "Use a strong database password and block access from other Wi-Fi devices unless required.",
        "শক্তিশালী ডাটাবেজ পাসওয়ার্ড দিন এবং অন্য ডিভাইস থেকে অ্যাক্সেস বন্ধ রাখুন।",
    ),
    5432: (
        "postgresql",
        "high",
        22,
        "PostgreSQL database is open on this device — restrict access if other PCs don't need it",
        "PostgreSQL ডাটাবেজ এই ডিভাইসে খোলা রয়েছে — অন্য পিসির প্রয়োজন না হলে বন্ধ রাখুন",
        "T1190",
        "Limit database connections to trusted apps only and turn on password login.",
        "কেবল বিশ্বস্ত অ্যাপের জন্য ডাটাবেজ সংযোগ সীমিত করুন এবং পাসওয়ার্ড চালু রাখুন।",
    ),
    27017: (
        "mongodb",
        "high",
        25,
        "MongoDB database is open on Wi-Fi — hackers target open databases for data theft",
        "MongoDB ডাটাবেজ ওয়াই-ফাইয়ে খোলা — তথ্য চুরির জন্য হ্যাকাররা এটি টার্গেট করে",
        "T1190",
        "Turn on database login authentication and block Wi-Fi access if only used locally.",
        "ডাটাবেজ পাসওয়ার্ড লগইন চালু করুন এবং কেবল নিজের ডিভাইসে সীমাবদ্ধ রাখুন।",
    ),
    1883: (
        "mqtt",
        "high",
        20,
        "Smart-home / IoT messaging service (MQTT) is running without encryption",
        "স্মার্ট হোম / IoT মেসেজিং সেবা (MQTT) এনক্রিপশন ছাড়াই চলছে",
        "CWE-319",
        "Keep smart-home devices on Guest Wi-Fi or turn on encrypted MQTTS in device settings.",
        "স্মার্ট ডিভাইসগুলোকে গেস্ট ওয়াই-ফাইয়ে রাখুন অথবা এনক্রিপ্টেড MQTTS চালু করুন।",
    ),
    22: (
        "ssh",
        "medium",
        10,
        "Remote command login (SSH) is open — attackers often try password guessing here",
        "রিমোট কমান্ড লগইন (SSH) চালু — হ্যাকাররা এখানে পাসওয়ার্ড অনুমানের চেষ্টা করতে পারে",
        "T1021.004",
        "Use a strong unique password or SSH login keys instead of default passwords.",
        "ডিফল্ট পাসওয়ার্ড বদলে শক্তিশালী পাসওয়ার্ড বা SSH কী ব্যবহার করুন।",
    ),
    80: (
        "http",
        "medium",
        12,
        "Unencrypted web / setup page (HTTP) is open on this device",
        "এনক্রিপশনবিহীন ওয়েব / সেটআপ পেজ (HTTP) এই ডিভাইসে খোলা রয়েছে",
        "CWE-319",
        "Make sure the admin setup page uses a strong password instead of the default one.",
        "ডিভাইসের সেটআপ বা অ্যাডমিন পেজে ডিফল্ট পাসওয়ার্ড বদলে শক্তিশালী পাসওয়ার্ড দিন।",
    ),
    8080: (
        "http-proxy",
        "medium",
        12,
        "Secondary web service (port 8080) is open — verify no admin panel is left unlocked",
        "অতিরিক্ত ওয়েব সার্ভিস (পোর্ট ৮০৮০) খোলা — কোনো অ্যাডমিন পেজ উন্মুক্ত কি না যাচাই করুন",
        "T1190",
        "Make sure any app running on port 8080 requires a password or is kept updated.",
        "পোর্ট ৮০৮০-এ চলা অ্যাপটি আপডেট রাখুন এবং পাসওয়ার্ড সুরক্ষা নিশ্চিত করুন।",
    ),
    443: (
        "https",
        "low",
        3,
        "Encrypted web page (HTTPS) is active",
        "সুরক্ষিত ওয়েব পেজ (HTTPS) চালু রয়েছে",
        "T1190",
        "Encrypted HTTPS is safe for normal browsing; keep device updates current.",
        "সুরক্ষিত HTTPS চালু আছে; ডিভাইসের নিয়মিত আপডেট রাখুন।",
    ),
    53: (
        "dns",
        "low",
        4,
        "Network name helper (DNS) is active on this device",
        "নেটওয়ার্ক নাম সহায়ক সেবা (DNS) এই ডিভাইসে চালু রয়েছে",
        "T1046",
        "Normal for Wi-Fi routers; ensure remote internet management is turned off.",
        "ওয়াই-ফাই রাউটারের জন্য স্বাভাবিক; রিমোট ইন্টারনেট অ্যাক্সেস বন্ধ আছে কি না দেখুন।",
    ),
    3000: (
        "prohori-console",
        "low",
        3,
        "This device runs the Prohori security dashboard website",
        "এই ডিভাইসটি প্রহরী নিরাপত্তা ড্যাশবোর্ড ওয়েবসাইট চালাচ্ছে",
        "T1190",
        "If using public Wi-Fi, set a PROHORI_API_KEY password for extra protection.",
        "পাবলিক ওয়াই-ফাইয়ে ব্যবহার করলে নিরাপত্তার জন্য PROHORI_API_KEY সেট করুন।",
    ),
    8000: (
        "prohori-event-api",
        "low",
        4,
        "Prohori security data service is listening on this device",
        "প্রহরী নিরাপত্তা ডাটা সার্ভিস এই ডিভাইসে চালু রয়েছে",
        "T1190",
        "Keep your computer's firewall enabled when connected to untrusted Wi-Fi.",
        "অচেনা ওয়াই-ফাইয়ে যুক্ত থাকলে কম্পিউটারের ফায়ারওয়াল চালু রাখুন।",
    ),
    8081: (
        "prohori-honeypot",
        "low",
        2,
        "Prohori decoy trap sensor is active to catch attackers safely",
        "হ্যাকারদের ধরতে প্রহরীর সুরক্ষিত ফাঁদ (Honeypot) চালু রয়েছে",
        "T1595.002",
        "Protected trap sensor is working normally — no action needed.",
        "সুরক্ষিত ফাঁদ সেন্সর সঠিকভাবে কাজ করছে — কিছু করার দরকার নেই।",
    ),
    8082: (
        "prohori-ratelimiter",
        "low",
        2,
        "Prohori traffic shield is active to block flood attacks",
        "অতিরিক্ত ট্রাফিক আক্রমণ ঠেকাতে প্রহরীর সুরক্ষা শিল্ড চালু রয়েছে",
        "T1499.002",
        "Traffic shield is actively protecting your services — no action needed.",
        "সুরক্ষা শিল্ড স্বাভাবিকভাবে কাজ করছে — কিছু করার দরকার নেই।",
    ),
    8083: (
        "prohori-discovery",
        "low",
        2,
        "Prohori device scanner helper is active",
        "প্রহরী ডিভাইস স্ক্যানার সহায়ক সেবা চালু রয়েছে",
        "T1046",
        "Scanner helper only checks your own local Wi-Fi — no action needed.",
        "স্ক্যানার কেবল আপনার নিজস্ব ওয়াই-ফাই পরীক্ষা করে — কিছু করার দরকার নেই।",
    ),
}

LAN_SECURITY_SCAN_PORTS: list[int] = list(PORT_SECURITY_PROFILES.keys())
_PROHORI_INTERNAL_PORTS = {3000, 8000, 8081, 8082, 8083}
_SEVERITY_ORDER = {"critical": 4, "high": 3, "medium": 2, "low": 1}

# Top IEEE OUI Manufacturer Database (100% offline air-gapped identification)
OUI_DATABASE: dict[str, tuple[str, str]] = {
    # Apple (iPhone, iPad, Mac, Apple Watch)
    "00:17:F2": ("Apple, Inc.", "laptop"),
    "00:1C:B3": ("Apple, Inc.", "laptop"),
    "00:23:12": ("Apple, Inc.", "laptop"),
    "00:25:00": ("Apple, Inc.", "laptop"),
    "00:26:08": ("Apple, Inc.", "laptop"),
    "04:0C:CE": ("Apple, Inc.", "mobile"),
    "04:15:52": ("Apple, Inc.", "mobile"),
    "04:54:53": ("Apple, Inc.", "mobile"),
    "10:93:E9": ("Apple, Inc.", "mobile"),
    "18:AF:61": ("Apple, Inc.", "mobile"),
    "20:A2:E4": ("Apple, Inc.", "mobile"),
    "28:CF:E9": ("Apple, Inc.", "mobile"),
    "3C:07:54": ("Apple, Inc.", "mobile"),
    "40:A6:D9": ("Apple, Inc.", "mobile"),
    "44:FB:42": ("Apple, Inc.", "mobile"),
    "48:D7:05": ("Apple, Inc.", "mobile"),
    "50:BC:96": ("Apple, Inc.", "mobile"),
    "60:03:08": ("Apple, Inc.", "mobile"),
    "64:20:0C": ("Apple, Inc.", "mobile"),
    "70:11:24": ("Apple, Inc.", "mobile"),
    "78:7B:8A": ("Apple, Inc.", "mobile"),
    "80:E6:50": ("Apple, Inc.", "mobile"),
    "84:38:35": ("Apple, Inc.", "mobile"),
    "88:66:5A": ("Apple, Inc.", "mobile"),
    "8C:85:90": ("Apple, Inc.", "mobile"),
    "90:FD:61": ("Apple, Inc.", "mobile"),
    "94:E9:6A": ("Apple, Inc.", "mobile"),
    "98:01:A7": ("Apple, Inc.", "mobile"),
    "9C:20:7B": ("Apple, Inc.", "mobile"),
    "A4:83:E7": ("Apple, Inc.", "mobile"),
    "AC:BC:32": ("Apple, Inc.", "mobile"),
    "B0:65:BD": ("Apple, Inc.", "mobile"),
    "B4:18:D1": ("Apple, Inc.", "mobile"),
    "B8:78:26": ("Apple, Inc.", "mobile"),
    "BC:52:B7": ("Apple, Inc.", "mobile"),
    "C0:F2:FB": ("Apple, Inc.", "mobile"),
    "C8:69:CD": ("Apple, Inc.", "mobile"),
    "D0:03:4B": ("Apple, Inc.", "mobile"),
    "D4:9A:20": ("Apple, Inc.", "mobile"),
    "DC:A9:04": ("Apple, Inc.", "mobile"),
    "E0:B9:BA": ("Apple, Inc.", "mobile"),
    "E4:CE:8F": ("Apple, Inc.", "mobile"),
    "F0:18:98": ("Apple, Inc.", "mobile"),
    "F4:0F:24": ("Apple, Inc.", "mobile"),
    "F8:38:80": ("Apple, Inc.", "mobile"),
    "FC:66:CF": ("Apple, Inc.", "mobile"),
    "FC:FC:48": ("Apple, Inc.", "mobile"),

    # Samsung Electronics (Galaxy Smartphones, Tablets, Smart TVs)
    "00:07:AB": ("Samsung Electronics", "mobile"),
    "00:12:47": ("Samsung Electronics", "mobile"),
    "00:15:99": ("Samsung Electronics", "mobile"),
    "00:21:19": ("Samsung Electronics", "mobile"),
    "00:23:D7": ("Samsung Electronics", "mobile"),
    "00:26:37": ("Samsung Electronics", "mobile"),
    "04:18:0F": ("Samsung Electronics", "mobile"),
    "08:D4:2B": ("Samsung Electronics", "mobile"),
    "08:EE:8B": ("Samsung Electronics", "mobile"),
    "14:49:E0": ("Samsung Electronics", "mobile"),
    "18:67:B0": ("Samsung Electronics", "mobile"),
    "18:83:BF": ("Samsung Electronics", "mobile"),
    "24:4B:FE": ("Samsung Electronics", "mobile"),
    "28:9A:4B": ("Samsung Electronics", "mobile"),
    "2C:AE:2B": ("Samsung Electronics", "mobile"),
    "30:07:4D": ("Samsung Electronics", "mobile"),
    "34:23:BA": ("Samsung Electronics", "mobile"),
    "38:0B:40": ("Samsung Electronics", "mobile"),
    "3C:62:00": ("Samsung Electronics", "mobile"),
    "44:80:EB": ("Samsung Electronics", "mobile"),
    "50:01:D9": ("Samsung Electronics", "mobile"),
    "54:92:BE": ("Samsung Electronics", "mobile"),
    "5C:E8:EB": ("Samsung Electronics", "mobile"),
    "60:6C:66": ("Samsung Electronics", "mobile"),
    "68:27:37": ("Samsung Electronics", "mobile"),
    "78:47:1D": ("Samsung Electronics", "mobile"),
    "88:75:56": ("Samsung Electronics", "mobile"),
    "90:18:7C": ("Samsung Electronics", "mobile"),
    "94:35:0A": ("Samsung Electronics", "mobile"),
    "A0:82:1F": ("Samsung Electronics", "mobile"),
    "A8:9F:BA": ("Samsung Electronics", "mobile"),
    "B0:C5:54": ("Samsung Electronics", "mobile"),
    "B8:5E:7B": ("Samsung Electronics", "mobile"),
    "BC:D0:74": ("Samsung Electronics", "mobile"),
    "C4:42:02": ("Samsung Electronics", "mobile"),
    "D0:17:6A": ("Samsung Electronics", "mobile"),
    "D4:E6:B7": ("Samsung Electronics", "mobile"),
    "E4:E0:C5": ("Samsung Electronics", "mobile"),
    "EC:1F:72": ("Samsung Electronics", "mobile"),
    "F4:7B:5E": ("Samsung Electronics", "mobile"),
    "F8:3F:51": ("Samsung Electronics", "mobile"),

    # Intel Corporate (Laptops, Desktops, NUCs, Wi-Fi Cards)
    "00:02:B3": ("Intel Corporate", "laptop"),
    "00:03:47": ("Intel Corporate", "laptop"),
    "00:0E:0C": ("Intel Corporate", "laptop"),
    "00:13:02": ("Intel Corporate", "laptop"),
    "00:13:E8": ("Intel Corporate", "laptop"),
    "00:15:00": ("Intel Corporate", "laptop"),
    "00:1E:67": ("Intel Corporate", "laptop"),
    "00:21:5C": ("Intel Corporate", "laptop"),
    "00:24:D7": ("Intel Corporate", "laptop"),
    "00:27:10": ("Intel Corporate", "laptop"),
    "04:ED:33": ("Intel Corporate", "laptop"),
    "08:11:96": ("Intel Corporate", "laptop"),
    "0C:8B:FD": ("Intel Corporate", "laptop"),
    "10:02:B5": ("Intel Corporate", "laptop"),
    "2C:DB:07": ("Intel Corporate", "laptop"),
    "34:13:E8": ("Intel Corporate", "laptop"),
    "3C:52:82": ("Intel Corporate", "laptop"),
    "40:EC:99": ("Intel Corporate", "laptop"),
    "48:51:B7": ("Intel Corporate", "laptop"),
    "4C:79:6E": ("Intel Corporate", "laptop"),
    "50:7B:9D": ("Intel Corporate", "laptop"),
    "54:14:F3": ("Intel Corporate", "laptop"),
    "58:94:6B": ("Intel Corporate", "laptop"),
    "5C:87:9C": ("Intel Corporate", "laptop"),
    "60:57:18": ("Intel Corporate", "laptop"),
    "64:00:6A": ("Intel Corporate", "laptop"),
    "68:05:CA": ("Intel Corporate", "laptop"),
    "6C:29:95": ("Intel Corporate", "laptop"),
    "70:CD:60": ("Intel Corporate", "laptop"),
    "74:70:FD": ("Intel Corporate", "laptop"),
    "78:2B:46": ("Intel Corporate", "laptop"),
    "7C:57:58": ("Intel Corporate", "laptop"),
    "80:86:F2": ("Intel Corporate", "laptop"),
    "84:A9:3E": ("Intel Corporate", "laptop"),
    "88:AE:DD": ("Intel Corporate", "laptop"),
    "8C:EC:4B": ("Intel Corporate", "laptop"),
    "90:2E:16": ("Intel Corporate", "laptop"),
    "94:E6:F7": ("Intel Corporate", "laptop"),
    "98:4F:EE": ("Intel Corporate", "laptop"),
    "9C:B6:54": ("Intel Corporate", "laptop"),
    "A4:4C:C8": ("Intel Corporate", "laptop"),
    "A8:60:B6": ("Intel Corporate", "laptop"),
    "AC:67:84": ("Intel Corporate", "laptop"),
    "B0:35:9F": ("Intel Corporate", "laptop"),
    "B4:96:91": ("Intel Corporate", "laptop"),
    "B8:85:84": ("Intel Corporate", "laptop"),
    "BC:0F:64": ("Intel Corporate", "laptop"),
    "C0:18:85": ("Intel Corporate", "laptop"),
    "C4:0D:CB": ("Intel Corporate", "laptop"),
    "C8:F7:50": ("Intel Corporate", "laptop"),
    "CC:96:E5": ("Intel Corporate", "laptop"),
    "D4:3B:04": ("Intel Corporate", "laptop"),
    "D8:F8:83": ("Intel Corporate", "laptop"),
    "DC:53:60": ("Intel Corporate", "laptop"),
    "E0:D5:5E": ("Intel Corporate", "laptop"),
    "E8:2A:44": ("Intel Corporate", "laptop"),
    "EC:F4:BB": ("Intel Corporate", "laptop"),
    "F0:D5:BF": ("Intel Corporate", "laptop"),
    "F4:6D:04": ("Intel Corporate", "laptop"),
    "F8:75:A4": ("Intel Corporate", "laptop"),

    # TP-Link Systems (Wi-Fi Routers, Access Points, Extenders)
    "00:0A:EB": ("TP-Link Systems Inc.", "router"),
    "00:14:78": ("TP-Link Systems Inc.", "router"),
    "00:19:E0": ("TP-Link Systems Inc.", "router"),
    "00:1D:0F": ("TP-Link Systems Inc.", "router"),
    "00:21:27": ("TP-Link Systems Inc.", "router"),
    "00:23:CD": ("TP-Link Systems Inc.", "router"),
    "00:25:86": ("TP-Link Systems Inc.", "router"),
    "10:27:F5": ("TP-Link Systems Inc.", "router"),
    "10:5A:95": ("TP-Link Systems Inc.", "router"),
    "14:75:90": ("TP-Link Systems Inc.", "router"),
    "14:CC:20": ("TP-Link Systems Inc.", "router"),
    "14:CF:92": ("TP-Link Systems Inc.", "router"),
    "18:A6:F7": ("TP-Link Systems Inc.", "router"),
    "1C:3B:F3": ("TP-Link Systems Inc.", "router"),
    "20:0C:C8": ("TP-Link Systems Inc.", "router"),
    "30:DE:4B": ("TP-Link Systems Inc.", "router"),
    "34:96:72": ("TP-Link Systems Inc.", "router"),
    "3C:46:D8": ("TP-Link Systems Inc.", "router"),
    "40:3F:8C": ("TP-Link Systems Inc.", "router"),
    "50:3A:A0": ("TP-Link Systems Inc.", "router"),
    "50:C7:BF": ("TP-Link Systems Inc.", "router"),
    "50:D4:F7": ("TP-Link Systems Inc.", "router"),
    "54:AF:97": ("TP-Link Systems Inc.", "router"),
    "54:C8:0F": ("TP-Link Systems Inc.", "router"),
    "5C:63:BF": ("TP-Link Systems Inc.", "router"),
    "60:32:B1": ("TP-Link Systems Inc.", "router"),
    "64:56:01": ("TP-Link Systems Inc.", "router"),
    "64:66:B3": ("TP-Link Systems Inc.", "router"),
    "64:70:02": ("TP-Link Systems Inc.", "router"),
    "6C:5A:B0": ("TP-Link Systems Inc.", "router"),
    "70:4F:57": ("TP-Link Systems Inc.", "router"),
    "74:05:A5": ("TP-Link Systems Inc.", "router"),
    "74:EA:3A": ("TP-Link Systems Inc.", "router"),
    "78:8C:54": ("TP-Link Systems Inc.", "router"),
    "7C:8B:CA": ("TP-Link Systems Inc.", "router"),
    "84:16:F9": ("TP-Link Systems Inc.", "router"),
    "84:D8:1B": ("TP-Link Systems Inc.", "router"),
    "8C:21:0A": ("TP-Link Systems Inc.", "router"),
    "90:F6:52": ("TP-Link Systems Inc.", "router"),
    "94:08:53": ("TP-Link Systems Inc.", "router"),
    "98:25:4A": ("TP-Link Systems Inc.", "router"),
    "9C:A6:15": ("TP-Link Systems Inc.", "router"),
    "A0:F3:C1": ("TP-Link Systems Inc.", "router"),
    "A4:2B:B0": ("TP-Link Systems Inc.", "router"),
    "AC:84:C6": ("TP-Link Systems Inc.", "router"),
    "B0:4E:26": ("TP-Link Systems Inc.", "router"),
    "B0:95:75": ("TP-Link Systems Inc.", "router"),
    "BC:46:99": ("TP-Link Systems Inc.", "router"),
    "C0:06:C3": ("TP-Link Systems Inc.", "router"),
    "C0:25:E9": ("TP-Link Systems Inc.", "router"),
    "C0:4A:00": ("TP-Link Systems Inc.", "router"),
    "C4:6E:1F": ("TP-Link Systems Inc.", "router"),
    "C8:3A:35": ("TP-Link Systems Inc.", "router"),
    "CC:32:E5": ("TP-Link Systems Inc.", "router"),
    "CC:34:29": ("TP-Link Systems Inc.", "router"),
    "D4:6E:0E": ("TP-Link Systems Inc.", "router"),
    "D8:0D:17": ("TP-Link Systems Inc.", "router"),
    "D8:47:32": ("TP-Link Systems Inc.", "router"),
    "DC:56:E7": ("TP-Link Systems Inc.", "router"),
    "E4:C3:2A": ("TP-Link Systems Inc.", "router"),
    "EC:08:6B": ("TP-Link Systems Inc.", "router"),
    "EC:17:2F": ("TP-Link Systems Inc.", "router"),
    "F4:F2:6D": ("TP-Link Systems Inc.", "router"),
    "F8:1A:67": ("TP-Link Systems Inc.", "router"),
    "F8:D1:11": ("TP-Link Systems Inc.", "router"),

    # Realtek Semiconductor (Network Adapters / Motherboards)
    "00:07:32": ("Realtek Semiconductor", "laptop"),
    "00:0B:2F": ("Realtek Semiconductor", "laptop"),
    "00:14:D1": ("Realtek Semiconductor", "laptop"),
    "00:E0:4C": ("Realtek Semiconductor", "laptop"),
    "04:7D:7B": ("Realtek Semiconductor", "laptop"),
    "10:65:30": ("Realtek Semiconductor", "laptop"),
    "14:DD:A9": ("Realtek Semiconductor", "laptop"),
    "20:76:93": ("Realtek Semiconductor", "laptop"),
    "2C:56:DC": ("Realtek Semiconductor", "laptop"),
    "38:D5:47": ("Realtek Semiconductor", "laptop"),
    "40:16:7E": ("Realtek Semiconductor", "laptop"),
    "44:8A:5B": ("Realtek Semiconductor", "laptop"),
    "48:5D:60": ("Realtek Semiconductor", "laptop"),
    "50:3E:AA": ("Realtek Semiconductor", "laptop"),
    "54:04:A6": ("Realtek Semiconductor", "laptop"),
    "6C:F0:49": ("Realtek Semiconductor", "laptop"),
    "74:D0:2B": ("Realtek Semiconductor", "laptop"),
    "80:3F:5D": ("Realtek Semiconductor", "laptop"),
    "9C:14:63": ("Realtek Semiconductor", "laptop"),
    "A0:B3:CC": ("Realtek Semiconductor", "laptop"),
    "B4:2E:99": ("Realtek Semiconductor", "laptop"),
    "C8:D3:FF": ("Realtek Semiconductor", "laptop"),
    "D8:5E:D3": ("Realtek Semiconductor", "laptop"),
    "F8:E4:3B": ("Realtek Semiconductor", "laptop"),

    # Google (Pixel, Nest, Chromecast, Home)
    "00:1A:11": ("Google, Inc.", "mobile"),
    "3C:5A:37": ("Google, Inc.", "iot"),
    "54:60:09": ("Google, Inc.", "iot"),
    "58:20:B1": ("Google, Inc.", "iot"),
    "60:45:BD": ("Google, Inc.", "iot"),
    "94:EB:CD": ("Google, Inc.", "mobile"),
    "A4:77:33": ("Google, Inc.", "iot"),
    "D8:6C:63": ("Google, Inc.", "iot"),
    "E4:F0:42": ("Google, Inc.", "mobile"),
    "F8:8F:C2": ("Google, Inc.", "mobile"),

    # Microsoft (Surface, Xbox, Windows Virtual Adapters)
    "00:15:5D": ("Microsoft Hyper-V", "server"),
    "00:17:FA": ("Microsoft Surface", "laptop"),
    "00:50:F2": ("Microsoft Surface", "laptop"),
    "28:16:A8": ("Microsoft Surface", "laptop"),
    "7C:1E:52": ("Microsoft Surface", "laptop"),
    "DC:B4:C4": ("Microsoft Surface", "laptop"),
    "F4:39:09": ("Microsoft Surface", "laptop"),

    # Raspberry Pi Foundation
    "28:CD:C1": ("Raspberry Pi Foundation", "iot"),
    "B8:27:EB": ("Raspberry Pi Foundation", "iot"),
    "D8:3A:DD": ("Raspberry Pi Foundation", "iot"),
    "DC:A6:32": ("Raspberry Pi Foundation", "iot"),
    "E4:5F:01": ("Raspberry Pi Foundation", "iot"),

    # Espressif Systems (Smart Home IoT, ESP32, ESP8266)
    "18:FE:34": ("Espressif IoT", "iot"),
    "24:0A:C4": ("Espressif IoT", "iot"),
    "24:62:AB": ("Espressif IoT", "iot"),
    "24:6F:28": ("Espressif IoT", "iot"),
    "24:A1:60": ("Espressif IoT", "iot"),
    "24:B2:DE": ("Espressif IoT", "iot"),
    "30:AE:A4": ("Espressif IoT", "iot"),
    "3C:71:BF": ("Espressif IoT", "iot"),
    "48:3F:DA": ("Espressif IoT", "iot"),
    "5C:CF:7F": ("Espressif IoT", "iot"),
    "60:01:94": ("Espressif IoT", "iot"),
    "84:0D:8E": ("Espressif IoT", "iot"),
    "84:F3:EB": ("Espressif IoT", "iot"),
    "A4:CF:12": ("Espressif IoT", "iot"),
    "AC:D0:74": ("Espressif IoT", "iot"),
    "BC:DD:C2": ("Espressif IoT", "iot"),
    "C4:4F:33": ("Espressif IoT", "iot"),
    "C8:2B:96": ("Espressif IoT", "iot"),
    "CC:50:E3": ("Espressif IoT", "iot"),
    "DC:4F:22": ("Espressif IoT", "iot"),

    # Tenda Technology (Wi-Fi Routers & Repeaters)
    "04:95:E6": ("Tenda Technology", "router"),
    "50:0F:F5": ("Tenda Technology", "router"),
    "B4:0F:3B": ("Tenda Technology", "router"),
    "CC:2D:21": ("Tenda Technology", "router"),
    "D8:32:14": ("Tenda Technology", "router"),

    # Cisco Meraki (University / Enterprise Wi-Fi Gateways & Access Points)
    "00:18:0A": ("Cisco Meraki", "router"),
    "88:15:44": ("Cisco Meraki", "router"),
    "AC:17:C8": ("Cisco Meraki", "router"),
    "E0:55:3D": ("Cisco Meraki", "router"),
}


_GENERIC_HARDWARE_STRINGS: frozenset[str] = frozenset({
    "",
    "system manufacturer",
    "system product name",
    "system family",
    "to be filled by o.e.m.",
    "to be filled by o.e.m",
    "default string",
    "not specified",
    "not available",
    "unknown",
    "none",
    "oem",
    "sku",
    "invalid",
    "0",
    "k",
    "android",
    "linux",
    "mobile",
    "windows",
})

_KNOWN_MOBILE_MODELS: dict[str, str] = {
    # Realme
    "RMX3085": "Realme 8",
    "RMX3081": "Realme 8 Pro",
    "RMX3241": "Realme 8 5G",
    "RMX3151": "Realme 8i",
    "RMX3261": "Realme C21Y",
    "RMX3201": "Realme C21",
    "RMX2001": "Realme 6",
    "RMX2151": "Realme 7",
    "RMX3360": "Realme GT Master",
    "RMX3393": "Realme 9 Pro+",
    "RMX3491": "Realme 9i",
    "RMX3630": "Realme 10",
    "RMX3710": "Realme C55",
    "RMX3741": "Realme 11 Pro+",
    "RMX3760": "Realme C53",
    "RMX3830": "Realme C67",
    "RMX3867": "Realme 12 Pro+",
    # Samsung Galaxy
    "SM-S928": "Samsung Galaxy S24 Ultra",
    "SM-S926": "Samsung Galaxy S24+",
    "SM-S921": "Samsung Galaxy S24",
    "SM-S918": "Samsung Galaxy S23 Ultra",
    "SM-S908": "Samsung Galaxy S22 Ultra",
    "SM-A556": "Samsung Galaxy A55",
    "SM-A546": "Samsung Galaxy A54",
    "SM-A536": "Samsung Galaxy A53",
    "SM-A356": "Samsung Galaxy A35",
    "SM-A346": "Samsung Galaxy A34",
    "SM-A256": "Samsung Galaxy A25",
    "SM-A155": "Samsung Galaxy A15",
    "SM-A156": "Samsung Galaxy A15 5G",
    "SM-A145": "Samsung Galaxy A14",
    "SM-A146": "Samsung Galaxy A14 5G",
    "SM-M346": "Samsung Galaxy M34",
    "SM-M146": "Samsung Galaxy M14",
    # Xiaomi / Redmi / POCO
    "23021RAA2Y": "Redmi Note 12",
    "23021RAAEG": "Redmi Note 12",
    "22101316G": "Redmi Note 12 Pro",
    "2312DRA50G": "Redmi Note 13 Pro",
    "23129RA5FL": "Redmi Note 13",
    "2201117TY": "Redmi Note 11",
    "2201117TG": "Redmi Note 11",
    "M2101K6G": "Redmi Note 10 Pro",
    "2209116AG": "Redmi Note 10 Pro",
    "2109119DG": "Xiaomi 11 Lite 5G NE",
    # Apple internal model identifiers (mDNS / sysctl)
    "IPHONE17,1": "iPhone 16 Pro",
    "IPHONE17,2": "iPhone 16 Pro Max",
    "IPHONE17,3": "iPhone 16",
    "IPHONE17,4": "iPhone 16 Plus",
    "IPHONE16,1": "iPhone 15 Pro",
    "IPHONE16,2": "iPhone 15 Pro Max",
    "IPHONE15,4": "iPhone 15",
    "IPHONE15,5": "iPhone 15 Plus",
    "IPHONE15,2": "iPhone 14 Pro",
    "IPHONE15,3": "iPhone 14 Pro Max",
    "IPHONE14,7": "iPhone 14",
    "IPHONE14,8": "iPhone 14 Plus",
    "IPHONE14,2": "iPhone 13 Pro",
    "IPHONE14,3": "iPhone 13 Pro Max",
    "IPHONE14,5": "iPhone 13",
    "IPHONE13,2": "iPhone 12",
    "IPHONE13,3": "iPhone 12 Pro",
    "IPHONE13,4": "iPhone 12 Pro Max",
    "IPHONE12,1": "iPhone 11",
    "IPHONE12,3": "iPhone 11 Pro",
    "IPHONE12,5": "iPhone 11 Pro Max",
}


def resolve_known_device_model(raw_token: str) -> str:
    """Resolve an observed phone, tablet, or Apple hardware identifier to a friendly model name."""
    token = _clean_device_label(str(raw_token or "").strip().strip('"').strip("'"), max_len=80)
    if not token or token.lower() in _GENERIC_HARDWARE_STRINGS:
        return ""
    upper = token.upper()
    if upper in _KNOWN_MOBILE_MODELS:
        return _KNOWN_MOBILE_MODELS[upper]
    for prefix, friendly in _KNOWN_MOBILE_MODELS.items():
        if len(prefix) >= 6 and upper.startswith(prefix):
            return friendly
    if re.match(r"^RMX\d{4}[A-Z]?$", upper):
        return f"Realme {upper}"
    if re.match(r"^SM-[A-Z0-9]{4,8}$", upper):
        return f"Samsung {upper}"
    if re.match(r"^(?:MACBOOKPRO|MACBOOKAIR|MACBOOK)\d", upper):
        return "MacBook Pro" if "PRO" in upper else ("MacBook Air" if "AIR" in upper else "MacBook")
    if re.match(r"^MAC\d+,\d+$", upper):
        return "Apple Mac"
    if re.match(r"^IPHONE\d+,\d+$", upper):
        return "Apple iPhone"
    if re.match(r"^IPAD\d+,\d+$", upper):
        return "Apple iPad"
    return token


def extract_device_model(user_agent: str = "", client_hint_model: str = "") -> str:
    """Extract an actual PC or phone model from browser Client Hints or User-Agent when present."""
    hint = resolve_known_device_model(client_hint_model)
    if hint:
        return hint
    if not user_agent:
        return ""
    for model_code, friendly in _KNOWN_MOBILE_MODELS.items():
        if "," not in model_code and re.search(rf"\b{re.escape(model_code)}\b", user_agent, flags=re.IGNORECASE):
            return friendly
    m_rmx = re.search(r"\b(RMX\d{4}[A-Z]?)\b", user_agent, flags=re.IGNORECASE)
    if m_rmx:
        return f"Realme {m_rmx.group(1).upper()}"
    m_named = re.search(
        r"\b((?:Pixel|Redmi|POCO|OnePlus|Nothing Phone|Infinix|TECNO|vivo|iQOO|OPPO|moto)\s+[A-Za-z0-9 +\-]{1,22}?)(?:\s+Build/|;|\))",
        user_agent,
        flags=re.IGNORECASE,
    )
    if m_named:
        candidate = m_named.group(1).strip()
        if candidate.lower() not in _GENERIC_HARDWARE_STRINGS:
            return candidate
    m_sm = re.search(r"\b(SM-[A-Z0-9]{4,8})\b", user_agent)
    if m_sm:
        return resolve_known_device_model(m_sm.group(1))
    return ""


def get_host_hardware_model() -> tuple[str, str]:
    """Read local PC/Mac manufacturer and actual hardware model from the OS SMBIOS/DMI tables."""
    mfg = ""
    product = ""
    family = ""
    try:
        if os.name == "nt":
            import winreg

            with winreg.OpenKey(
                winreg.HKEY_LOCAL_MACHINE,
                r"HARDWARE\DESCRIPTION\System\BIOS",
            ) as key:
                for val_name, slot in (
                    ("SystemManufacturer", "mfg"),
                    ("SystemProductName", "product"),
                    ("SystemFamily", "family"),
                ):
                    try:
                        raw_val, _ = winreg.QueryValueEx(key, val_name)
                        cleaned = _clean_device_label(str(raw_val or ""), max_len=72)
                        if cleaned.lower() in _GENERIC_HARDWARE_STRINGS:
                            cleaned = ""
                        if slot == "mfg":
                            mfg = cleaned
                        elif slot == "product":
                            product = cleaned
                        else:
                            family = cleaned
                    except OSError:
                        pass
        elif sys.platform == "darwin":
            out = subprocess.check_output(["sysctl", "-n", "hw.model"], text=True, timeout=1.5, errors="ignore")
            raw_mac = _clean_device_label(out, max_len=64)
            return ("Apple", resolve_known_device_model(raw_mac) or raw_mac)
        else:
            dmi = Path("/sys/class/dmi/id")
            if (dmi / "sys_vendor").exists():
                v = _clean_device_label((dmi / "sys_vendor").read_text(encoding="utf-8", errors="ignore"), max_len=48)
                if v.lower() not in _GENERIC_HARDWARE_STRINGS:
                    mfg = v
            if (dmi / "product_name").exists():
                p = _clean_device_label((dmi / "product_name").read_text(encoding="utf-8", errors="ignore"), max_len=72)
                if p.lower() not in _GENERIC_HARDWARE_STRINGS:
                    product = p
            if not product and (dmi / "product_family").exists():
                f = _clean_device_label((dmi / "product_family").read_text(encoding="utf-8", errors="ignore"), max_len=72)
                if f.lower() not in _GENERIC_HARDWARE_STRINGS:
                    family = f
    except Exception as exc:
        logger.debug("OS hardware model lookup skipped: %s", exc)

    chosen = product or family
    if not chosen and mfg:
        return (mfg, "")
    if not chosen:
        return ("", "")

    # Lenovo SMBIOS often puts an internal SKU in SystemProductName and the marketing name in SystemFamily
    if family and len(chosen) <= 10 and len(family) > len(chosen) and not family.lower().startswith("103c_"):
        chosen = family

    # Shorten noisy verbose vendors like "ASUSTeK COMPUTER INC." or "Dell Inc." / "LENOVO"
    short_mfg = mfg
    if "asus" in mfg.lower():
        short_mfg = "ASUS"
    elif "lenovo" in mfg.lower():
        short_mfg = "Lenovo"
    elif mfg.lower().startswith("dell"):
        short_mfg = "Dell"
    elif "hewlett" in mfg.lower() or mfg.upper() == "HP":
        short_mfg = "HP"
    elif "acer" in mfg.lower():
        short_mfg = "Acer"
    elif "micro-star" in mfg.lower() or mfg.upper() == "MSI":
        short_mfg = "MSI"

    if short_mfg and short_mfg.lower() not in chosen.lower():
        return (short_mfg, _clean_device_label(f"{short_mfg} {chosen}", max_len=76))
    return (short_mfg or mfg, chosen)


def is_locally_administered_mac(mac: str) -> bool:
    """Detect if MAC address is locally administered (IEEE 802 randomized privacy address used by iOS & Android)."""
    try:
        first_byte = int(mac.replace("-", ":").split(":")[0], 16)
        return (first_byte & 0x02) != 0
    except Exception:
        return False


def resolve_mac_vendor_and_type(mac: str, is_gateway: bool = False) -> tuple[str, str]:
    """Offline IEEE OUI lookup returning (manufacturer_name, device_type_hint)."""
    clean = mac.replace("-", ":").upper()
    prefix = clean[:8]

    if prefix in OUI_DATABASE:
        vendor_name, dev_type = OUI_DATABASE[prefix]
        return (vendor_name, "router" if is_gateway else dev_type)

    if is_gateway:
        return ("Default Gateway", "router")

    if is_locally_administered_mac(clean):
        return ("Private / Randomized MAC (iOS/Android Privacy)", "mobile")

    return ("Generic Network Host", "laptop")


def format_discovered_device_name(
    *,
    vendor: str,
    dev_type: str,
    is_gateway: bool,
    hostname: str = "",
    ssdp_name: str = "",
    is_private_mac: bool = False,
    device_model: str = "",
) -> str:
    """Build a clear, honest human-readable LAN device label preferring actual hardware models."""
    resolved_model = resolve_known_device_model(device_model) if device_model else ""
    if is_gateway:
        if resolved_model:
            return f"Main Router — {resolved_model}"
        if ssdp_name:
            return f"Main Router — {ssdp_name}"
        if hostname:
            return f"Router / Gateway — {hostname} ({vendor})"
        if vendor and vendor != "Default Gateway":
            return f"Router / Default Gateway ({vendor})"
        return "Router / Default Gateway"

    if dev_type == "router":
        if resolved_model:
            return f"Sub-Router / Repeater — {resolved_model}"
        if ssdp_name:
            return f"Sub-Router / Repeater — {ssdp_name}"
        if hostname:
            return f"{hostname} (Router / Repeater · {vendor})"
        if vendor and vendor != "Default Gateway":
            return f"Router / Repeater ({vendor})"
        return "Secondary Router / Repeater"

    if resolved_model:
        if hostname and hostname.lower() not in resolved_model.lower() and not is_private_mac:
            return f"{resolved_model} ({hostname})"
        return resolved_model

    if ssdp_name:
        return ssdp_name if (not vendor or is_private_mac or vendor.lower() in ssdp_name.lower()) else f"{ssdp_name} ({vendor})"

    if is_private_mac:
        return f"{hostname} (Private MAC)" if hostname else "Phone / Tablet (Private MAC)"

    if hostname:
        return f"{hostname} ({vendor})"

    return f"{vendor} Device"


def get_primary_lan_ip() -> str:
    """Return host's primary non-loopback IPv4 address on LAN."""
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        # Does not actually transmit packets
        s.connect(("8.8.8.8", 80))
        ip = s.getsockname()[0]
    except Exception:
        ip = "127.0.0.1"
    finally:
        s.close()
    return ip


def get_default_gateway_ip() -> str | None:
    """Find default gateway IP (Wi-Fi router) from OS routing table."""
    try:
        if os.name == "nt":
            output = subprocess.check_output(["route", "print", "0.0.0.0"], text=True, errors="ignore")
            for line in output.splitlines():
                line = line.strip()
                if line.startswith("0.0.0.0"):
                    parts = line.split()
                    if len(parts) >= 3 and parts[2].count(".") == 3:
                        return parts[2]
        else:
            output = subprocess.check_output(["ip", "route", "show", "default"], text=True, errors="ignore")
            m = re.search(r"default via ([0-9.]+)", output)
            if m:
                return m.group(1)
    except Exception as e:
        logger.debug(f"Could not determine default gateway: {e}")
    return None


def get_host_device_info() -> dict[str, Any]:
    """Return local host machine identity enriched with its actual OS hardware model."""
    local_ip = get_primary_lan_ip()
    hostname = socket.gethostname()
    manufacturer, hw_model = get_host_hardware_model()
    return {
        "ip": local_ip,
        "hostname": hostname,
        "manufacturer": manufacturer,
        "device_model": hw_model,
        "device_name": f"{hw_model} ({hostname})" if hw_model else f"{hostname} (Host Server)",
        "device_type": "server",
    }


def _clean_device_label(raw: str, max_len: int = 64) -> str:
    """Strip control characters and clamp untrusted LAN-advertised device labels."""
    cleaned = re.sub(r"[\x00-\x1f\x7f]+", " ", raw or "").strip()
    cleaned = re.sub(r"\s+", " ", cleaned)
    return cleaned[:max_len]


def _parse_upnp_device_xml(xml_text: str) -> str:
    """Safely extract manufacturer + friendlyName/modelName/modelNumber from bounded UPnP XML via regex (no XXE)."""
    if not xml_text:
        return ""
    snippet = xml_text[:16384]

    def _tag(name: str) -> str:
        m = re.search(rf"<{name}>([^<]{{1,120}})</{name}>", snippet, flags=re.IGNORECASE)
        return _clean_device_label(m.group(1), max_len=60) if m else ""

    manufacturer = _tag("manufacturer")
    friendly = _tag("friendlyName")
    model = _tag("modelName")
    model_num = _tag("modelNumber")
    label = friendly or model
    if model_num and model_num.lower() not in (label or "").lower():
        if not label:
            label = model_num
        elif len(model_num) <= 20 and not any(tok in label.lower() for tok in model_num.lower().split()):
            label = _clean_device_label(f"{label} {model_num}", max_len=60)
    if manufacturer and label:
        if manufacturer.lower() in label.lower():
            return _clean_device_label(label)
        return _clean_device_label(f"{manufacturer} {label}")
    return label or manufacturer


def _probe_http_device_title_sync(ip: str, ports: list[dict[str, Any]], timeout: float = 0.5) -> str:
    """Extract a concrete device/router title from an open local LAN HTTP admin UI (bounded, no redirects)."""
    if not _is_safe_lan_probe_ip(ip) or ip.startswith("127."):
        return ""
    open_port_nums = [int(p.get("port", 0)) for p in ports if p.get("port") in (80, 8080)]
    if not open_port_nums:
        return ""
    opener = urllib.request.build_opener(_NoRedirectHandler)
    ignored = {"login", "home", "index", "welcome", "error", "404", "403", "router", "admin"}
    for port in open_port_nums[:2]:
        try:
            url = f"http://{ip}:{port}/" if port != 80 else f"http://{ip}/"
            req = urllib.request.Request(url, headers={"User-Agent": "Prohori-LAN-Discovery/1.0"})
            with opener.open(req, timeout=timeout) as resp:
                html = resp.read(8192).decode("utf-8", errors="ignore")
            m = re.search(r"<title[^>]*>([^<]{2,80})</title>", html, flags=re.IGNORECASE)
            if m:
                title = _clean_device_label(m.group(1), max_len=60)
                if title and title.lower() not in ignored:
                    return title
        except Exception:
            continue
    return ""


class _NoRedirectHandler(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req: Any, fp: Any, code: int, msg: str, headers: Any, newurl: str) -> None:
        return None


def _is_safe_ssdp_location_url(location_url: str) -> bool:
    """Allow SSDP XML fetches only from plain HTTP URLs pointing directly to private non-loopback LAN IPs."""
    try:
        parsed = urllib.parse.urlparse(location_url.strip())
        if parsed.scheme.lower() != "http" or not parsed.hostname:
            return False
        ip_obj = ipaddress.ip_address(parsed.hostname)
        if ip_obj.is_loopback or ip_obj.is_link_local or ip_obj.is_multicast or ip_obj.is_unspecified:
            return False
        if not ip_obj.is_private:
            return False
        if parsed.port is not None and not (1 <= parsed.port <= 65535):
            return False
        return True
    except ValueError:
        return False


def discover_ssdp_names(local_ip: str, timeout: float = 0.65) -> dict[str, str]:
    """Send a bounded SSDP M-SEARCH on the local LAN and return {ip: friendly_name} for UPnP devices."""
    results: dict[str, str] = {}
    if not _is_safe_lan_probe_ip(local_ip) or local_ip.startswith("127."):
        return results
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM, socket.IPPROTO_UDP)
    try:
        sock.setsockopt(socket.IPPROTO_IP, socket.IP_MULTICAST_TTL, 2)
        sock.bind((local_ip, 0))
        sock.settimeout(timeout)
        msg = (
            b"M-SEARCH * HTTP/1.1\r\n"
            b"HOST: 239.255.255.250:1900\r\n"
            b'MAN: "ssdp:discover"\r\n'
            b"MX: 1\r\n"
            b"ST: ssdp:all\r\n\r\n"
        )
        sock.sendto(msg, ("239.255.255.250", 1900))
        locations: dict[str, str] = {}
        while len(locations) < 16:
            try:
                data, addr = sock.recvfrom(2048)
            except TimeoutError:
                break
            except OSError:
                break
            src_ip = addr[0]
            if src_ip in locations or not _is_safe_lan_probe_ip(src_ip):
                continue
            for line in data.decode("utf-8", errors="ignore").splitlines():
                if line.lower().startswith("location:"):
                    loc = line.split(":", 1)[1].strip()
                    if _is_safe_ssdp_location_url(loc):
                        loc_host = urllib.parse.urlparse(loc).hostname
                        if loc_host == src_ip:
                            locations[src_ip] = loc
                    break
    except OSError:
        return results
    finally:
        sock.close()

    opener = urllib.request.build_opener(_NoRedirectHandler)
    for src_ip, loc in locations.items():
        try:
            req = urllib.request.Request(loc, headers={"User-Agent": "Prohori-LAN-Discovery/1.0"})
            with opener.open(req, timeout=0.6) as resp:
                raw_xml = resp.read(16384).decode("utf-8", errors="ignore")
            label = _parse_upnp_device_xml(raw_xml)
            if label:
                results[src_ip] = label
        except Exception:
            continue
    return results


def _build_mdns_ptr_query(ip: str) -> bytes:
    rev = ".".join(reversed(ip.split("."))) + ".in-addr.arpa"
    header = b"\x00\x00\x00\x00\x00\x01\x00\x00\x00\x00\x00\x00"
    question = b"".join(bytes([len(part)]) + part.encode("ascii") for part in rev.split(".")) + b"\x00"
    return header + question + b"\x00\x0c\x80\x01"


def _parse_mdns_ptr_answers(pkt: bytes) -> list[str]:
    names: list[str] = []
    if len(pkt) < 12:
        return names
    idx = 12
    qd_count = struct.unpack("!H", pkt[4:6])[0]
    an_count = struct.unpack("!H", pkt[6:8])[0]

    def read_name(offset: int) -> tuple[str, int]:
        parts: list[str] = []
        jumped = False
        orig = offset
        steps = 0
        while offset < len(pkt) and steps < 32:
            steps += 1
            length = pkt[offset]
            if length == 0:
                if not jumped:
                    orig = offset + 1
                break
            if (length & 0xC0) == 0xC0:
                if offset + 1 >= len(pkt):
                    break
                ptr = ((length & 0x3F) << 8) | pkt[offset + 1]
                if ptr >= len(pkt):
                    break
                if not jumped:
                    orig = offset + 2
                jumped = True
                offset = ptr
            else:
                if offset + 1 + length > len(pkt):
                    break
                parts.append(pkt[offset + 1 : offset + 1 + length].decode("utf-8", errors="ignore"))
                offset += 1 + length
        return ".".join(parts), orig

    for _ in range(min(qd_count, 8)):
        _, idx = read_name(idx)
        idx += 4
    for _ in range(min(an_count, 8)):
        if idx >= len(pkt):
            break
        _, idx = read_name(idx)
        if idx + 10 > len(pkt):
            break
        rtype, _, _, rdlen = struct.unpack("!HHIH", pkt[idx : idx + 10])
        idx += 10
        if rtype == 12 and idx + rdlen <= len(pkt):
            target, _ = read_name(idx)
            cleaned = _clean_device_label(target.removesuffix(".local"), max_len=60)
            if cleaned:
                names.append(cleaned)
        idx += rdlen
    return names


def _build_mdns_service_query(service_name: str) -> bytes:
    header = b"\x00\x00\x00\x00\x00\x01\x00\x00\x00\x00\x00\x00"
    question = b"".join(bytes([len(p)]) + p.encode("ascii") for p in service_name.split(".")) + b"\x00"
    return header + question + b"\x00\x0c\x80\x01"


def _parse_mdns_packet_info(pkt: bytes) -> dict[str, str]:
    """Extract PTR hostnames, SRV instance/target names, and TXT model/fn metadata from an mDNS response."""
    info: dict[str, str] = {}
    if len(pkt) < 12:
        return info
    idx = 12
    qd_count = struct.unpack("!H", pkt[4:6])[0]
    an_count = struct.unpack("!H", pkt[6:8])[0]
    ns_count = struct.unpack("!H", pkt[8:10])[0]
    ar_count = struct.unpack("!H", pkt[10:12])[0]

    def read_name(offset: int) -> tuple[str, int]:
        parts: list[str] = []
        jumped = False
        orig = offset
        steps = 0
        while offset < len(pkt) and steps < 32:
            steps += 1
            length = pkt[offset]
            if length == 0:
                if not jumped:
                    orig = offset + 1
                break
            if (length & 0xC0) == 0xC0:
                if offset + 1 >= len(pkt):
                    break
                ptr = ((length & 0x3F) << 8) | pkt[offset + 1]
                if ptr >= len(pkt):
                    break
                if not jumped:
                    orig = offset + 2
                jumped = True
                offset = ptr
            else:
                if offset + 1 + length > len(pkt):
                    break
                parts.append(pkt[offset + 1 : offset + 1 + length].decode("utf-8", errors="ignore"))
                offset += 1 + length
        return ".".join(parts), orig

    for _ in range(min(qd_count, 8)):
        _, idx = read_name(idx)
        idx += 4

    for _ in range(min(an_count + ns_count + ar_count, 24)):
        if idx >= len(pkt):
            break
        rr_name, idx = read_name(idx)
        if idx + 10 > len(pkt):
            break
        rtype, _, _, rdlen = struct.unpack("!HHIH", pkt[idx : idx + 10])
        idx += 10
        rdata_end = min(idx + rdlen, len(pkt))
        if rtype == 12 and rdata_end <= len(pkt):
            target, _ = read_name(idx)
            cleaned = _clean_device_label(target.removesuffix(".local"), max_len=60)
            if cleaned and "hostname" not in info:
                # Avoid raw service types when capturing device names
                if not cleaned.startswith("_"):
                    short = cleaned.split("._")[0].strip()
                    if short:
                        info["hostname"] = short
        elif rtype == 33 and idx + 6 < rdata_end:
            target, _ = read_name(idx + 6)
            cleaned = _clean_device_label(target.removesuffix(".local"), max_len=60)
            if cleaned and "hostname" not in info:
                info["hostname"] = cleaned
            instance_part = _clean_device_label(rr_name.split("._")[0], max_len=60)
            if instance_part and "instance" not in info:
                info["instance"] = instance_part
        elif rtype == 16 and idx < rdata_end:
            pos = idx
            while pos < rdata_end:
                tlen = pkt[pos]
                pos += 1
                if pos + tlen > rdata_end:
                    break
                kv = pkt[pos : pos + tlen].decode("utf-8", errors="ignore")
                pos += tlen
                if "=" in kv:
                    k, v = kv.split("=", 1)
                    kl = k.strip().lower()
                    val = _clean_device_label(v, max_len=60)
                    if not val:
                        continue
                    if kl in ("model", "md", "am"):
                        info["model"] = resolve_known_device_model(val) or val
                    elif kl in ("fn", "n") and "friendly" not in info:
                        info["friendly"] = val
        idx = rdata_end
    return info


def discover_mdns_names(ips: list[str], local_ip: str, timeout: float = 0.55) -> dict[str, str]:
    """Query reverse-PTR & DNS-SD service TXT models via mDNS (iPhone/Mac/Android/Cast models)."""
    results: dict[str, str] = {}
    targets = [ip for ip in ips[:24] if _is_safe_lan_probe_ip(ip) and not ip.startswith("127.")]
    if not targets or not _is_safe_lan_probe_ip(local_ip) or local_ip.startswith("127."):
        return results
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM, socket.IPPROTO_UDP)
    try:
        sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        try:
            sock.bind((local_ip, 0))
        except OSError:
            sock.bind(("", 0))
        try:
            mreq = struct.pack("=4s4s", socket.inet_aton("224.0.0.251"), socket.inet_aton(local_ip))
            sock.setsockopt(socket.IPPROTO_IP, socket.IP_ADD_MEMBERSHIP, mreq)
        except OSError:
            pass
        sock.settimeout(timeout)
        for ip in targets:
            try:
                sock.sendto(_build_mdns_ptr_query(ip), ("224.0.0.251", 5353))
            except OSError:
                continue
        for svc in (
            "_device-info._tcp.local",
            "_companion-link._tcp.local",
            "_airplay._tcp.local",
            "_googlecast._tcp.local",
            "_smb._tcp.local",
        ):
            try:
                sock.sendto(_build_mdns_service_query(svc), ("224.0.0.251", 5353))
            except OSError:
                continue
        per_ip: dict[str, dict[str, str]] = {}
        while len(per_ip) < len(targets) + 4:
            try:
                data, addr = sock.recvfrom(4096)
            except TimeoutError:
                break
            except OSError:
                break
            src_ip = addr[0]
            if src_ip == local_ip or src_ip not in targets:
                continue
            parsed = _parse_mdns_packet_info(data)
            if not parsed:
                continue
            merged = per_ip.setdefault(src_ip, {})
            for key, val in parsed.items():
                if val and key not in merged:
                    merged[key] = val
        for src_ip, info in per_ip.items():
            best = info.get("model") or info.get("friendly") or info.get("instance") or info.get("hostname") or ""
            if info.get("model") and info.get("friendly") and info["model"].lower() not in info["friendly"].lower():
                best = f"{info['model']} ({info['friendly']})"
            if best:
                results[src_ip] = _clean_device_label(best, max_len=64)
    except OSError:
        return results
    finally:
        sock.close()
    return results


def _query_nbns_name_sync(ip: str, timeout: float = 0.25) -> str:
    """Query NetBIOS Node Status (UDP 137) to recover Windows/Samba hostnames on local LAN."""
    if not _is_safe_lan_probe_ip(ip) or ip.startswith("127."):
        return ""
    query = b"\x80\x94\x00\x00\x00\x01\x00\x00\x00\x00\x00\x00 CKAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA\x00\x00!\x00\x01"
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        sock.settimeout(timeout)
        sock.sendto(query, (ip, 137))
        data, _ = sock.recvfrom(1024)
        if len(data) < 57:
            return ""
        num_names = data[56]
        offset = 57
        for _ in range(min(num_names, 16)):
            if offset + 18 > len(data):
                break
            raw_name = data[offset : offset + 15].decode("ascii", errors="ignore").strip()
            suffix = data[offset + 15]
            flags = struct.unpack("!H", data[offset + 16 : offset + 18])[0]
            is_group = bool(flags & 0x8000)
            if suffix == 0x00 and not is_group and raw_name:
                return _clean_device_label(raw_name, max_len=48)
            offset += 18
    except Exception:
        return ""
    finally:
        sock.close()
    return ""


def parse_system_arp_table() -> list[dict[str, str]]:
    """Parse ARP entries from the OS kernel ARP table."""
    try:
        output = subprocess.check_output(["arp", "-a"], text=True, errors="ignore")
    except Exception as e:
        logger.warning(f"Failed to execute arp -a: {e}")
        return []

    entries = []
    current_iface = None
    for line in output.splitlines():
        line = line.strip()
        if "Interface:" in line:
            m = re.search(r"Interface:\s+([0-9.]+)", line)
            if m:
                current_iface = m.group(1)
        elif line:
            m = re.match(r"([0-9]{1,3}(?:\.[0-9]{1,3}){3})\s+([0-9a-fA-F]{2}(?:[:-][0-9a-fA-F]{2}){5})\s+(\w+)", line)
            if m:
                ip, mac, arp_type = m.group(1), m.group(2).replace(":", "-").upper(), m.group(3).lower()
                try:
                    ip_obj = ipaddress.ip_address(ip)
                    # Exclude multicast, broadcast, and incomplete zero-MAC entries
                    if (
                        ip_obj.is_multicast
                        or ip.endswith(".255")
                        or ip == "255.255.255.255"
                        or mac in ("FF-FF-FF-FF-FF-FF", "00-00-00-00-00-00")
                    ):
                        continue
                    entries.append({
                        "interface": current_iface or "",
                        "ip": ip,
                        "mac": mac,
                        "type": arp_type
                    })
                except Exception:
                    pass
    return entries


async def sweep_local_subnet(subnet_prefix: str = "", timeout: float = 0.28) -> list[str]:
    """
    Rapidly sweep the local /24 subnet using non-invasive UDP/TCP probes.
    This prompts the OS kernel to refresh the local ARP cache table so active devices
    (including routers, PCs, and awake phones) appear reliably.
    """
    if not subnet_prefix:
        local_ip = get_primary_lan_ip()
        parts = local_ip.split(".")
        if len(parts) == 4 and parts[0] in ("192", "10", "172"):
            subnet_prefix = f"{parts[0]}.{parts[1]}.{parts[2]}"
        else:
            subnet_prefix = "192.168.1"

    loop = asyncio.get_running_loop()

    async def probe_single(target_ip: str):
        # 1. Send 1-byte UDP probes to trigger kernel ARP lookup across mDNS/NBNS ports
        for udp_port in (5353, 137):
            try:
                s_udp = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
                s_udp.setblocking(False)
                s_udp.sendto(b"\x00", (target_ip, udp_port))
                s_udp.close()
            except Exception:
                pass

        # 2. Fast TCP connect to common host/router/mobile ports (HTTP, HTTPS, SMB, Apple lockdownd)
        for port in (80, 443, 445, 62078):
            s_tcp = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            s_tcp.setblocking(False)
            try:
                await asyncio.wait_for(loop.sock_connect(s_tcp, (target_ip, port)), timeout=timeout)
                s_tcp.close()
                return target_ip
            except Exception:
                s_tcp.close()
        return None

    tasks = [probe_single(f"{subnet_prefix}.{i}") for i in range(1, 255)]
    results = await asyncio.gather(*tasks, return_exceptions=True)
    # Give OS ARP cache a short settle window for late wireless replies from phones/repeaters
    await asyncio.sleep(0.25)
    return [r for r in results if isinstance(r, str) and r]


async def test_ip_reachability(ip: str, timeout: float = 0.3) -> bool:
    """Test whether an IP address is actively reachable right now."""
    loop = asyncio.get_running_loop()
    for port in (80, 443, 445, 8080, 53):
        s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        s.setblocking(False)
        try:
            await asyncio.wait_for(loop.sock_connect(s, (ip, port)), timeout=timeout)
            s.close()
            return True
        except Exception:
            s.close()
    return False


def _resolve_hostname_sync(ip: str) -> str:
    try:
        return socket.gethostbyaddr(ip)[0]
    except Exception:
        return ""


async def _resolve_hostname_async(ip: str, timeout: float = 0.4) -> str:
    try:
        return await asyncio.wait_for(asyncio.to_thread(_resolve_hostname_sync, ip), timeout=timeout)
    except Exception:
        return ""


def _is_safe_lan_probe_ip(ip_str: str) -> bool:
    """Strictly restrict active socket probes to private LAN or loopback IPs (blocks metadata/WAN SSRF)."""
    try:
        ip_obj = ipaddress.ip_address(ip_str.strip())
    except ValueError:
        return False
    if ip_obj.is_link_local or ip_obj.is_multicast or ip_obj.is_unspecified:
        return False
    return bool(ip_obj.is_private or ip_obj.is_loopback)


async def _probe_single_security_port(ip: str, port: int, timeout: float = 0.22) -> dict[str, Any] | None:
    """Non-invasively check if a LAN service port is open and grab safe header banners."""
    profile = PORT_SECURITY_PROFILES.get(port)
    service_name = profile[0] if profile else f"tcp-{port}"
    port_risk = profile[1] if profile else "low"
    reason_en = profile[3] if profile else f"Open TCP port {port}"
    reason_bn = profile[4] if profile else f"খোলা TCP পোর্ট {port}"
    ref_id = profile[5] if profile else "T1046"

    writer: asyncio.StreamWriter | None = None
    try:
        reader, active_writer = await asyncio.wait_for(asyncio.open_connection(ip, port), timeout=timeout)
        writer = active_writer
        banner = ""
        try:
            if port in (80, 8000, 8080, 8081, 8082, 8083, 3000):
                active_writer.write(b"HEAD / HTTP/1.0\r\nHost: " + ip.encode("ascii") + b"\r\n\r\n")
                await active_writer.drain()
            raw = await asyncio.wait_for(reader.read(256), timeout=0.25)
            banner = raw.decode(errors="ignore").strip().splitlines()[0] if raw else ""
        except Exception:
            banner = ""

        cves: list[dict[str, Any]] = []
        if _kb_cve_matcher is not None:
            cves = _kb_cve_matcher.match_banner(banner, service=service_name, port=port)

        return {
            "port": port,
            "protocol": "tcp",
            "service": service_name,
            "risk": port_risk,
            "banner": banner or "no banner observed",
            "banner_observed": bool(banner),
            "confidence": "banner_confirmed" if banner else "inferred_from_port",
            "reason_en": reason_en,
            "reason_bn": reason_bn,
            "reference_id": ref_id,
            "cve_matches": cves,
        }
    except Exception:
        return None
    finally:
        if writer is not None:
            writer.close()
            try:
                await writer.wait_closed()
            except Exception:
                pass


async def inspect_host_ports(ip: str, timeout: float = 0.22) -> list[dict[str, Any]]:
    """Inspect active ports & service CVE exposure on a single validated LAN IP."""
    if not _is_safe_lan_probe_ip(ip):
        return []
    results = await asyncio.gather(
        *[_probe_single_security_port(ip, p, timeout=timeout) for p in LAN_SECURITY_SCAN_PORTS],
        return_exceptions=True,
    )
    open_ports = [r for r in results if isinstance(r, dict)]
    open_ports.sort(key=lambda item: (-_SEVERITY_ORDER.get(str(item.get("risk", "low")), 0), int(item.get("port", 0))))
    return open_ports


def assess_device_security(
    device: dict[str, Any],
    db_intel: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Compute honest, explainable risk score, vulnerability list, and target classification for a device."""
    enriched = dict(device)
    open_ports: list[dict[str, Any]] = list(enriched.get("open_ports") or [])
    intel = db_intel or {}

    vulnerabilities: list[dict[str, Any]] = []
    seen_vuln_ids: set[str] = set()
    reasons_en: list[str] = []
    reasons_bn: list[str] = []
    remediations_en: list[str] = []
    remediations_bn: list[str] = []

    score = 0
    is_gateway = bool(enriched.get("is_gateway"))
    is_local_host = bool(enriched.get("is_local_host"))
    has_console = bool(enriched.get("has_active_console"))
    dev_type = str(enriched.get("device_type") or "unknown")
    mac_vendor = str(enriched.get("mac_vendor") or "")

    # 1. Inspect open service ports & banner CVE matches
    non_internal_ports = [p for p in open_ports if int(p.get("port", 0)) not in _PROHORI_INTERNAL_PORTS]
    for p_info in open_ports:
        port_num = int(p_info.get("port", 0))
        profile = PORT_SECURITY_PROFILES.get(port_num)
        for cve in p_info.get("cve_matches") or []:
            cve_id = str(cve.get("cve_id", ""))
            if cve_id and cve_id not in seen_vuln_ids:
                seen_vuln_ids.add(cve_id)
                sev = str(cve.get("severity", "medium")).lower()
                score += {"critical": 45, "high": 35, "medium": 20, "low": 10}.get(sev, 15)
                vulnerabilities.append({
                    "id": cve_id,
                    "title": str(cve.get("name", cve_id)),
                    "severity": sev,
                    "cvss": cve.get("cvss"),
                    "port": port_num,
                    "source": "banner_cve_match",
                    "mitigation": str(cve.get("mitigation", "")),
                })
                reasons_en.append(
                    f"Outdated software found ({cve.get('name')} / {cve_id}) on port {port_num} — attackers can use this weakness."
                )
                reasons_bn.append(
                    f"পুরোনো বা দুর্বল সফটওয়্যার পাওয়া গেছে: {cve.get('name')} ({cve_id}) — এটি দ্রুত আপডেট করা উচিত।"
                )

        if profile:
            _, p_sev, p_pts, r_en, r_bn, ref_id, rem_en, rem_bn = profile
            score += p_pts
            if p_sev in ("critical", "high") or (is_gateway and port_num in (22, 23, 80, 8080)):
                vuln_key = f"EXP-{ref_id}-{port_num}"
                if vuln_key not in seen_vuln_ids:
                    seen_vuln_ids.add(vuln_key)
                    vulnerabilities.append({
                        "id": ref_id,
                        "title": r_en,
                        "severity": p_sev,
                        "cvss": None,
                        "port": port_num,
                        "source": "exposed_service",
                        "mitigation": rem_en,
                    })
                if r_en not in reasons_en:
                    reasons_en.append(r_en)
                    reasons_bn.append(r_bn)
                if rem_en not in remediations_en:
                    remediations_en.append(rem_en)
                    remediations_bn.append(rem_bn)

    # 2. Correlate persisted telemetry (alerts, active incidents, blocked status)
    alerts_count = int(intel.get("correlated_alerts_count", 0))
    alerts_as_target = int(intel.get("alerts_as_target", 0))
    alerts_as_source = int(intel.get("alerts_as_source", 0))
    highest_alert_sev = str(intel.get("highest_alert_severity", "")).lower()
    active_incident_id = intel.get("active_incident_id")
    is_blocked = bool(intel.get("is_blocked", False))

    for ev_cve in intel.get("event_cves") or []:
        cid = str(ev_cve.get("cve_id", ""))
        if cid and cid not in seen_vuln_ids:
            seen_vuln_ids.add(cid)
            sev = str(ev_cve.get("severity", "high")).lower()
            score += {"critical": 40, "high": 30, "medium": 18, "low": 10}.get(sev, 15)
            vulnerabilities.append({
                "id": cid,
                "title": str(ev_cve.get("name", cid)),
                "severity": sev,
                "cvss": ev_cve.get("cvss"),
                "port": ev_cve.get("port"),
                "source": "scanner_event",
                "mitigation": str(ev_cve.get("mitigation", "")),
            })

    if active_incident_id:
        score += 30
        reasons_en.append(
            f"Recent attacks or warnings were detected involving this device ({alerts_count} alert(s) recorded)."
        )
        reasons_bn.append(
            f"এই ডিভাইসকে ঘিরে সম্প্রতি {alerts_count}টি নিরাপত্তা সতর্কতা শনাক্ত হয়েছে।"
        )
    elif alerts_count > 0:
        score += {"critical": 28, "high": 22, "medium": 15, "low": 8}.get(highest_alert_sev, 10)
        reasons_en.append(
            f"Security monitor noticed {alerts_count} alert(s) involving this device."
        )
        reasons_bn.append(
            f"এই ডিভাইস সম্পর্কিত {alerts_count}টি নিরাপত্তা সতর্কতা পাওয়া গেছে।"
        )

    if is_blocked:
        score = max(score, 65)
        reasons_en.append("Prohori automatically blocked this device because of suspicious activity.")
        reasons_bn.append("সন্দেহজনক কার্যকলাপের কারণে প্রহরী এই ডিভাইসটিকে ব্লক করেছে।")

    # 3. Structural infrastructure & device role exposure assessment
    if is_gateway:
        score += 15
        reasons_en.append(
            "This is your main Wi-Fi router — every device connects through it, so hackers target routers first."
        )
        reasons_bn.append(
            "এটি আপনার প্রধান ওয়াই-ফাই রাউটার — সব ডিভাইস এর মাধ্যমে চলে বলে হ্যাকাররা আগে রাউটারকে টার্গেট করে।"
        )
        remediations_en.append("Change your router's default login password and keep its software updated.")
        remediations_bn.append("রাউটারের ডিফল্ট পাসওয়ার্ড পরিবর্তন করুন এবং সফটওয়্যার আপডেট রাখুন।")
    elif dev_type == "router":
        score += 10
        reasons_en.append(
            "This looks like a secondary Wi-Fi router or repeater — attackers also test default passwords on extra routers."
        )
        reasons_bn.append(
            "এটি একটি অতিরিক্ত ওয়াই-ফাই রাউটার বা রিপিটার — হ্যাকাররা অতিরিক্ত রাউটারেও ডিফল্ট পাসওয়ার্ড পরীক্ষা করে।"
        )
        remediations_en.append("Change the sub-router/repeater admin password and keep its firmware updated.")
        remediations_bn.append("অতিরিক্ত রাউটার বা রিপিটারের অ্যাডমিন পাসওয়ার্ড পরিবর্তন করুন এবং ফার্মওয়্যার আপডেট রাখুন।")

    if is_local_host:
        if non_internal_ports:
            score += 8
        reasons_en.append(
            "This computer runs Prohori security controls, making it an important target to protect."
        )
        reasons_bn.append(
            "এই কম্পিউটারটি প্রহরী নিরাপত্তা ব্যবস্থা চালাচ্ছে, তাই এটি সুরক্ষিত রাখা জরুরি।"
        )
        if has_console:
            remediations_en.append("Turn on password protection (PROHORI_API_KEY) and keep Windows Firewall ON on public Wi-Fi.")
            remediations_bn.append("পাবলিক ওয়াই-ফাইয়ে পাসওয়ার্ড (PROHORI_API_KEY) ও ফায়ারওয়াল চালু রাখুন।")

    if dev_type == "iot":
        score += 12
        reasons_en.append(
            "Smart gadget / IoT device — these often keep weak default passwords that attackers test first."
        )
        reasons_bn.append(
            "স্মার্ট ডিভাইস / IoT — এসব ডিভাইসে প্রায়ই দুর্বল ডিফল্ট পাসওয়ার্ড থাকায় সহজেই আক্রমণের ঝুঁকি থাকে।"
        )
        remediations_en.append("Connect smart gadgets to Guest Wi-Fi so they cannot reach your computers.")
        remediations_bn.append("স্মার্ট ডিভাইসগুলোকে গেস্ট ওয়াই-ফাইয়ে রাখুন যাতে মূল পিসি নিরাপদ থাকে।")

    if "Generic Network Host" in mac_vendor and not is_gateway and not is_local_host:
        score += 6
        reasons_en.append("Unknown device brand — make sure you recognize this phone or PC on your Wi-Fi.")
        reasons_bn.append("অজানা নির্মাতা — এই ডিভাইসটি আপনার পরিচিত কি না ওয়াই-ফাই তালিকা থেকে যাচাই করুন।")

    score = min(100, max(0, score))

    if score >= 75:
        risk_level = "critical"
    elif score >= 45:
        risk_level = "high"
    elif score >= 20:
        risk_level = "medium"
    else:
        risk_level = "low"

    is_vulnerable = any(v.get("source") == "banner_cve_match" or v.get("severity") in ("critical", "high") for v in vulnerabilities)
    high_value_port = any(int(p.get("port", 0)) in (21, 22, 23, 80, 445, 3306, 3389, 5432, 6379, 8000, 8080) for p in open_ports)
    is_attack_target = bool(
        is_gateway
        or dev_type == "router"
        or (is_local_host and (len(open_ports) > 0 or alerts_as_target > 0))
        or alerts_as_target > 0
        or is_vulnerable
        or high_value_port
    )

    if is_vulnerable:
        exposure_role = "vulnerable"
    elif alerts_as_source > 0 or is_blocked:
        exposure_role = "suspicious_source"
    elif is_attack_target:
        exposure_role = "active_target"
    else:
        exposure_role = "monitored_low_risk"

    if is_vulnerable:
        target_en = f"Has {len(vulnerabilities)} security weakness(es) — easy target unless fixed"
        target_bn = f"{len(vulnerabilities)}টি নিরাপত্তা দুর্বলতা রয়েছে — ঠিক না করলে হ্যাক হতে পারে"
    elif exposure_role == "suspicious_source":
        target_en = "Blocked or flagged for suspicious network behavior"
        target_bn = "সন্দেহজনক কার্যকলাপের কারণে সতর্কতা বা ব্লক করা হয়েছে"
    elif is_attack_target:
        target_en = "Possible hacker target — important device (router/server) or open service"
        target_bn = "হ্যাকারদের সম্ভাব্য টার্গেট — গুরুত্বপূর্ণ ডিভাইস (রাউটার/সার্ভার) বা খোলা সেবা রয়েছে"
    else:
        target_en = "Looks safe — no dangerous open services or active threats found"
        target_bn = "নিরাপদ আছে — কোনো বিপজ্জনক সেবা বা সক্রিয় আক্রমণ পাওয়া যায়নি"

    if not reasons_en:
        reasons_en.append("No unsafe open services, software weaknesses, or security alerts were found.")
        reasons_bn.append("কোনো বিপজ্জনক পোর্ট, সফটওয়্যার দুর্বলতা বা সতর্কতা পাওয়া যায়নি।")

    if not remediations_en:
        remediations_en.append("No urgent action needed right now. Keep your device updated.")
        remediations_bn.append("এই মুহূর্তে বাড়তি কিছু করার দরকার নেই। ডিভাইস নিয়মিত আপডেট রাখুন।")

    enriched.update({
        "risk_score": score,
        "risk_level": risk_level,
        "exposure_role": exposure_role,
        "is_vulnerable": is_vulnerable,
        "is_attack_target": is_attack_target,
        "is_blocked": is_blocked,
        "correlated_alerts_count": alerts_count,
        "active_incident_id": active_incident_id,
        "open_ports": open_ports,
        "vulnerabilities": vulnerabilities,
        "risk_reasons_en": reasons_en,
        "risk_reasons_bn": reasons_bn,
        "target_likelihood_en": target_en,
        "target_likelihood_bn": target_bn,
        "remediation_en": remediations_en[0],
        "remediation_bn": remediations_bn[0],
    })
    return enriched


_LAST_SCAN_META: dict[str, Any] = {"ap_isolation_detected": False}


def get_last_scan_meta() -> dict[str, Any]:
    """Return metadata flags from the latest LAN discovery run (e.g., AP isolation / Proxy ARP)."""
    return dict(_LAST_SCAN_META)


def filter_proxy_arp_entries(
    entries: list[dict[str, str]],
    gateway_ip: str | None = None,
) -> tuple[list[dict[str, str]], bool]:
    """Drop Proxy-ARP phantom entries where a gateway/controller MAC answers for many isolated IPs."""
    if not entries:
        return [], False

    mac_non_gw_counts: dict[str, int] = {}
    gateway_mac = ""
    for e in entries:
        ip = e.get("ip", "")
        mac = e.get("mac", "").upper()
        if not mac:
            continue
        if gateway_ip and ip == gateway_ip:
            gateway_mac = mac
        else:
            mac_non_gw_counts[mac] = mac_non_gw_counts.get(mac, 0) + 1

    proxy_macs: set[str] = set()
    if gateway_mac and mac_non_gw_counts.get(gateway_mac, 0) >= 3:
        proxy_macs.add(gateway_mac)
    for mac, count in mac_non_gw_counts.items():
        if count >= 8:
            proxy_macs.add(mac)

    if not proxy_macs:
        return list(entries), False

    filtered = [
        e
        for e in entries
        if (gateway_ip and e.get("ip") == gateway_ip) or e.get("mac", "").upper() not in proxy_macs
    ]
    return filtered, True


def is_lan_scan_enabled() -> bool:
    """Active LAN port scanning is opt-in (ENABLE_LAN_SCAN=true); passive ARP listing runs by default."""
    return os.getenv("ENABLE_LAN_SCAN", "false").strip().lower() in ("1", "true", "yes")


async def discover_lan_endpoints(active_port_scan: bool | None = None) -> list[dict[str, Any]]:
    """
    Perform non-blocking LAN discovery and optional opt-in port/CVE risk inspection.
    When active_port_scan is False (default background behavior), avoids port probing LAN peers
    and uses passive OS ARP cache + offline OUI lookup unless operator runs explicit scan or sets ENABLE_LAN_SCAN=true.
    """
    run_active = is_lan_scan_enabled() if active_port_scan is None else active_port_scan
    local_info = await asyncio.to_thread(get_host_device_info)
    local_ip = local_info["ip"]
    gateway_ip = await asyncio.to_thread(get_default_gateway_ip)

    if run_active:
        # Step 1: Rapid subnet sweep to prompt ARP population (opt-in active mode only)
        try:
            await sweep_local_subnet()
        except Exception as e:
            logger.debug(f"Subnet sweep error: {e}")

    # Step 2: Read OS ARP table off the event loop and strip Proxy-ARP phantoms (e.g., campus Wi-Fi isolation)
    arp_entries = await asyncio.to_thread(parse_system_arp_table)
    discovered: list[dict[str, Any]] = []
    seen_ips: set[str] = {local_ip}

    raw_unique_entries: list[dict[str, str]] = []
    for entry in arp_entries:
        ip = entry["ip"]
        if ip not in seen_ips:
            seen_ips.add(ip)
            raw_unique_entries.append(entry)

    unique_entries, proxy_arp_detected = filter_proxy_arp_entries(raw_unique_entries, gateway_ip=gateway_ip)
    _LAST_SCAN_META["ap_isolation_detected"] = proxy_arp_detected
    if proxy_arp_detected:
        logger.info(
            "Proxy-ARP / AP client isolation detected (%d phantom entries collapsed to %d peer(s)).",
            len(raw_unique_entries) - len(unique_entries),
            len(unique_entries),
        )

    probe_targets = unique_entries[:24] if run_active else []
    target_ips = [entry["ip"] for entry in unique_entries]
    hostnames_task = asyncio.gather(*[_resolve_hostname_async(entry["ip"]) for entry in unique_entries])
    # Passive broadcast identity lookups (SSDP/mDNS) identify router/phone models without TCP port probing
    ssdp_task = asyncio.to_thread(discover_ssdp_names, local_ip, 0.55 if run_active else 0.35)
    mdns_task = asyncio.to_thread(discover_mdns_names, target_ips, local_ip, 0.55 if run_active else 0.35)
    if run_active:
        host_ports_task = inspect_host_ports(local_ip)
        lan_ports_task = asyncio.gather(*[inspect_host_ports(entry["ip"]) for entry in probe_targets])
        nbns_task = asyncio.gather(*[asyncio.to_thread(_query_nbns_name_sync, ip) for ip in target_ips[:24]])
        hostnames, ssdp_names, mdns_names, host_open_ports, lan_ports_list, nbns_names = await asyncio.gather(
            hostnames_task,
            ssdp_task,
            mdns_task,
            host_ports_task,
            lan_ports_task,
            nbns_task,
        )
    else:
        hostnames, ssdp_names, mdns_names = await asyncio.gather(hostnames_task, ssdp_task, mdns_task)
        host_open_ports = []
        lan_ports_list = []
        nbns_names = []

    http_titles: list[str] = [""] * len(unique_entries)
    if run_active:
        http_titles = list(
            await asyncio.gather(
                *[
                    asyncio.to_thread(
                        _probe_http_device_title_sync,
                        unique_entries[i]["ip"],
                        lan_ports_list[i] if i < len(lan_ports_list) else [],
                    )
                    if (unique_entries[i]["ip"] not in ssdp_names and i < len(lan_ports_list))
                    else asyncio.sleep(0, result="")
                    for i in range(len(unique_entries))
                ]
            )
        )

    # Include the Host Server machine with live inspected ports + risk profile & real PC model
    discovered.append(
        assess_device_security({
            "device_id": f"host_{local_ip.replace('.', '_')}",
            "device_name": local_info["device_name"],
            "device_model": local_info.get("device_model", ""),
            "ip_address": local_ip,
            "mac_address": "HOST_INTERFACE",
            "mac_vendor": local_info.get("manufacturer") or "Host Operating System",
            "device_type": "server",
            "discovery_source": "lan_arp_scan",
            "status": "reachable",
            "is_local_host": True,
            "is_gateway": False,
            "has_active_console": False,
            "open_ports": host_open_ports,
            "last_seen": datetime.now(UTC).isoformat(),
        })
    )

    for idx, (entry, hostname) in enumerate(zip(unique_entries, hostnames, strict=True)):
        ip = entry["ip"]
        mac = entry["mac"]
        is_gw = (ip == gateway_ip)
        vendor, dev_type = resolve_mac_vendor_and_type(mac, is_gateway=is_gw)
        nbns_name = nbns_names[idx] if idx < len(nbns_names) else ""
        friendly_ssdp = ssdp_names.get(ip, "")
        mdns_name = mdns_names.get(ip, "")
        http_title = http_titles[idx] if idx < len(http_titles) else ""
        best_name = _clean_device_label(hostname or nbns_name, max_len=60)
        resolved_model = _clean_device_label(mdns_name or friendly_ssdp or http_title, max_len=64)
        is_private_mac = "Private / Randomized MAC" in vendor

        device_name = format_discovered_device_name(
            vendor=vendor,
            dev_type=dev_type,
            is_gateway=is_gw,
            hostname=best_name,
            ssdp_name=friendly_ssdp or http_title,
            is_private_mac=is_private_mac,
            device_model=resolved_model,
        )

        ep_ports = lan_ports_list[idx] if idx < len(lan_ports_list) else []
        ep_status = "reachable" if (is_gw or len(ep_ports) > 0) else "detected"

        discovered.append(
            assess_device_security({
                "device_id": f"lan_{ip.replace('.', '_')}",
                "device_name": device_name,
                "device_model": resolved_model or extract_device_model(best_name),
                "ip_address": ip,
                "mac_address": mac,
                "mac_vendor": vendor,
                "device_type": dev_type,
                "discovery_source": "lan_arp_scan",
                "status": ep_status,
                "is_local_host": False,
                "is_gateway": is_gw,
                "has_active_console": False,
                "open_ports": ep_ports,
                "last_seen": datetime.now(UTC).isoformat(),
            })
        )

    return discovered
