"""
CVE Correlation Engine.
Prevents rediscovery of known eBPF vulnerabilities.
"""

class CVEMapper:
    def __init__(self):
        self.cve_db = {
            "CVE-2023-2163": "Incorrect register state pruning",
            "CVE-2022-23222": "Unprivileged pointer arithmetic",
            "CVE-2021-3490": "Bitwise AND 32-bit truncation"
        }

    def check_overlap(self, crash_pattern):
        """Cross-references crash location and type against the database."""
        for cve, desc in self.cve_db.items():
            if any(term in crash_pattern for term in desc.split()):
                return cve
        return None
