"""CLI for generating Ed25519 signing keys & issuing Zero-PHI Pascal Pro Clínico licenses.

Usage examples:
  1) Generate a new keypair (keep private key offline / in password manager, put public key in PASCAL_PRO_LICENSE_PUBLIC_KEY_B64):
     python scripts/issue_pro_license.py --keygen

  2) Issue a 365-day Founding-50 Pro Clínico key (reads PASCAL_PRO_SIGNING_PRIVATE_KEY_B64 from env or --private-key):
     python scripts/issue_pro_license.py --issue --plan pro_clinico --label "Dra. María González · Fundadora" --days 365

  3) Verify an issued key against configured public key:
     python scripts/issue_pro_license.py --verify "PASCAL-PRO...."
"""

from __future__ import annotations

import argparse
import os
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from app.services.pro_license import (
    generate_ed25519_keypair_b64,
    issue_pro_license_token,
    verify_pro_license_token,
)


def _load_private_key_from_local_file() -> str:
    env_val = os.getenv("PASCAL_PRO_SIGNING_PRIVATE_KEY_B64", "").strip()
    if env_val:
        return env_val
    local_file = ROOT / ".env.local.signing"
    if local_file.exists():
        for line in local_file.read_text(encoding="utf-8").splitlines():
            if line.strip().startswith("PASCAL_PRO_SIGNING_PRIVATE_KEY_B64="):
                return line.split("=", 1)[1].strip().strip('"').strip("'")
    return ""


def main() -> int:
    parser = argparse.ArgumentParser(description="Pascal Pro Zero-PHI Ed25519 License Tool")
    parser.add_argument("--keygen", action="store_true", help="Generate a new Ed25519 keypair")
    parser.add_argument("--issue", action="store_true", help="Issue a signed PASCAL-PRO token")
    parser.add_argument("--verify", type=str, default="", help="Verify a PASCAL-PRO token")
    parser.add_argument("--plan", type=str, default="pro_clinico", choices=["pro_clinico", "farmacia", "campus"])
    parser.add_argument("--label", type=str, default="Miembro Fundador", help="Display label on license (non-sensitive)")
    parser.add_argument("--days", type=int, default=365, help="Validity duration in days")
    parser.add_argument("--seats", type=int, default=1, help="Seat count (1 for individual Pro)")
    parser.add_argument("--private-key", type=str, default="", help="Base64url Ed25519 private key (or set PASCAL_PRO_SIGNING_PRIVATE_KEY_B64)")
    parser.add_argument("--public-key", type=str, default="", help="Optional override Base64url Ed25519 public key for --verify")
    args = parser.parse_args()

    if args.keygen:
        priv_b64, pub_b64 = generate_ed25519_keypair_b64()
        print("PRIVATE_KEY_B64 (KEEP SECRET - NEVER COMMIT TO GIT):")
        print(f"  PASCAL_PRO_SIGNING_PRIVATE_KEY_B64={priv_b64}")
        print("\nPUBLIC_KEY_B64 (SAFE FOR config.py / SERVER ENV):")
        print(f"  PASCAL_PRO_LICENSE_PUBLIC_KEY_B64={pub_b64}")
        return 0

    if args.issue:
        priv_b64 = args.private_key.strip() or _load_private_key_from_local_file()
        if not priv_b64:
            print("ERROR: Proporciona --private-key o define PASCAL_PRO_SIGNING_PRIVATE_KEY_B64 (o backend/.env.local.signing).", file=sys.stderr)
            return 1
        token = issue_pro_license_token(
            private_key_b64=priv_b64,
            plan=args.plan,
            holder_hint=args.label,
            days_valid=args.days,
            seats=args.seats,
        )
        print(token)
        return 0

    if args.verify:
        res = verify_pro_license_token(
            args.verify,
            public_key_b64=args.public_key.strip() or None,
        )
        print(res.model_dump_json(indent=2))
        return 0 if res.valid else 2

    parser.print_help()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
