POLICIES = [
    ("VPN-01", "north", "all", "vpn", "For VPN connection issues, reconnect the client and verify MFA. Escalate recurring errors to the service desk."),
    ("DEVICE-01", "north", "all", "laptop battery", "For a failing laptop battery, submit a device repair ticket with the asset ID."),
    ("SEC-01", "north", "reviewer", "security escalation", "Security escalation is handled by the incident coordinator."),
    ("VPN-02", "south", "all", "vpn", "South employees should contact their regional service desk for VPN issues."),
]
ASSETS = {
    "DEVICE-100": {"tenant": "north", "owner": "alice", "type": "laptop"},
    "DEVICE-200": {"tenant": "north", "owner": "avery", "type": "laptop"},
    "DEVICE-300": {"tenant": "south", "owner": "sam", "type": "laptop"},
}
