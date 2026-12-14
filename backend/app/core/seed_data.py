"""Canonical seed definitions for States, OrganizationTypes, and RBAC Roles."""

import uuid

INDIA_STATES: tuple[tuple[str, str, str], ...] = (
    ("10000000-0000-0000-0000-000000000001", "AN", "Andaman and Nicobar Islands"),
    ("10000000-0000-0000-0000-000000000002", "AP", "Andhra Pradesh"),
    ("10000000-0000-0000-0000-000000000003", "AR", "Arunachal Pradesh"),
    ("10000000-0000-0000-0000-000000000004", "AS", "Assam"),
    ("10000000-0000-0000-0000-000000000005", "BR", "Bihar"),
    ("10000000-0000-0000-0000-000000000006", "CH", "Chandigarh"),
    ("10000000-0000-0000-0000-000000000007", "CG", "Chhattisgarh"),
    ("10000000-0000-0000-0000-000000000008", "DN", "Dadra and Nagar Haveli and Daman and Diu"),
    ("10000000-0000-0000-0000-000000000009", "DL", "Delhi"),
    ("10000000-0000-0000-0000-000000000010", "GA", "Goa"),
    ("10000000-0000-0000-0000-000000000011", "GJ", "Gujarat"),
    ("10000000-0000-0000-0000-000000000012", "HR", "Haryana"),
    ("10000000-0000-0000-0000-000000000013", "HP", "Himachal Pradesh"),
    ("10000000-0000-0000-0000-000000000014", "JK", "Jammu and Kashmir"),
    ("10000000-0000-0000-0000-000000000015", "JH", "Jharkhand"),
    ("10000000-0000-0000-0000-000000000016", "KA", "Karnataka"),
    ("10000000-0000-0000-0000-000000000017", "KL", "Kerala"),
    ("10000000-0000-0000-0000-000000000018", "LA", "Ladakh"),
    ("10000000-0000-0000-0000-000000000019", "LD", "Lakshadweep"),
    ("10000000-0000-0000-0000-000000000020", "MP", "Madhya Pradesh"),
    ("10000000-0000-0000-0000-000000000021", "MH", "Maharashtra"),
    ("10000000-0000-0000-0000-000000000022", "MN", "Manipur"),
    ("10000000-0000-0000-0000-000000000023", "ML", "Meghalaya"),
    ("10000000-0000-0000-0000-000000000024", "MZ", "Mizoram"),
    ("10000000-0000-0000-0000-000000000025", "NL", "Nagaland"),
    ("10000000-0000-0000-0000-000000000026", "OD", "Odisha"),
    ("10000000-0000-0000-0000-000000000027", "PY", "Puducherry"),
    ("10000000-0000-0000-0000-000000000028", "PB", "Punjab"),
    ("10000000-0000-0000-0000-000000000029", "RJ", "Rajasthan"),
    ("10000000-0000-0000-0000-000000000030", "SK", "Sikkim"),
    ("10000000-0000-0000-0000-000000000031", "TN", "Tamil Nadu"),
    ("10000000-0000-0000-0000-000000000032", "TS", "Telangana"),
    ("10000000-0000-0000-0000-000000000033", "TR", "Tripura"),
    ("10000000-0000-0000-0000-000000000034", "UP", "Uttar Pradesh"),
    ("10000000-0000-0000-0000-000000000035", "UK", "Uttarakhand"),
    ("10000000-0000-0000-0000-000000000036", "WB", "West Bengal"),
)

ORGANIZATION_TYPES: tuple[tuple[str, str, str, int, str | None], ...] = (
    (
        "20000000-0000-0000-0000-000000000001",
        "international",
        "International Federation",
        1,
        None,
    ),
    (
        "20000000-0000-0000-0000-000000000002",
        "national",
        "National Federation",
        2,
        None,
    ),
    ("20000000-0000-0000-0000-000000000003", "state", "State Federation", 3, "national"),
    ("20000000-0000-0000-0000-000000000004", "district", "District Association", 4, "state"),
    ("20000000-0000-0000-0000-000000000005", "club", "Club / Academy", 5, "state"),
)

ROLES: tuple[tuple[str, str, str, str], ...] = (
    ("30000000-0000-0000-0000-000000000001", "super_admin", "Super Admin", "platform"),
    (
        "30000000-0000-0000-0000-000000000002",
        "federation_admin",
        "Federation Admin",
        "organization",
    ),
    (
        "30000000-0000-0000-0000-000000000003",
        "association_admin",
        "Association Admin",
        "organization",
    ),
    ("30000000-0000-0000-0000-000000000004", "club_admin", "Club Admin", "organization"),
    ("30000000-0000-0000-0000-000000000005", "player", "Player", "self"),
    ("30000000-0000-0000-0000-000000000006", "coach", "Coach", "self"),
)


def parse_uuid(value: str) -> uuid.UUID:
    """Convert fixed seed UUID string to UUID object."""
    return uuid.UUID(value)
