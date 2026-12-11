"""Spray history, harvest-date calculation, and Spray Passport service."""

from __future__ import annotations

import secrets
import sqlite3
import uuid
from datetime import date, datetime, timedelta, timezone
from typing import Optional

from .models import SprayRecordCreateRequest


SPRAY_PASSPORT_DISCLAIMER_EN = (
    "This is a spray-history record, not a laboratory pesticide-residue certificate. "
    "Meeting the Pre-Harvest Interval (PHI) does not by itself guarantee produce is residue-free."
)
SPRAY_PASSPORT_DISCLAIMER_KN = (
    "ಇದು ಕೇವಲ ಸಿಂಪಡಣೆ ಇತಿಹಾಸದ ದಾಖಲೆಯಾಗಿದೆ, ಪ್ರಯೋಗಾಲಯದ ರಾಸಾಯನಿಕ ಅವಶೇಷ (Residue) ಪ್ರಮಾಣಪತ್ರವಲ್ಲ. "
    "ಕಾಯುವ ಅವಧಿ (PHI) ಪೂರೈಸಿದ ಮಾತ್ರಕ್ಕೆ ಉತ್ಪನ್ನವು ಸಂಪೂರ್ಣ ರಾಸಾಯನಿಕ ಮುಕ್ತವಾಗಿದೆ ಎಂದು ಖಾತರಿಪಡಿಸುವುದಿಲ್ಲ."
)


def compute_earliest_harvest_date(application_date_str: str, phi_days: Optional[int]) -> Optional[str]:
    if phi_days is None:
        return None
    app_date = date.fromisoformat(application_date_str)
    return (app_date + timedelta(days=phi_days)).isoformat()


def create_spray_record(conn: sqlite3.Connection, req: SprayRecordCreateRequest) -> dict:
    record_id = f"spray-{uuid.uuid4().hex[:10]}"
    passport_token = f"KK-{secrets.token_hex(4).upper()}"
    created_at = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

    # Never invent PHI: only use verified PHI from DB or explicitly provided verified PHI
    phi_days = req.phi_days
    phi_source = req.phi_source
    if req.product_id and phi_days is None:
        # Check if DB has an approved use with verified PHI for this crop & pest
        use_row = conn.execute(
            """
            SELECT au.phi_days, s.publisher, s.checked_at
            FROM approved_uses au
            JOIN sources s ON s.id = au.source_id
            WHERE au.product_id = ? AND lower(au.crop) = lower(?) AND lower(au.pest) = lower(?)
              AND au.is_prohibited = 0 AND au.verification_status = 'VERIFIED'
            """,
            (req.product_id, req.crop, req.pest),
        ).fetchone()
        if use_row and use_row["phi_days"] is not None:
            phi_days = use_row["phi_days"]
            phi_source = f"{use_row['publisher']} (checked {use_row['checked_at']})"

    earliest_harvest = compute_earliest_harvest_date(req.application_date, phi_days)

    conn.execute(
        """
        INSERT INTO spray_records
        (id, farmer_alias, product_id, product_name, formulation, active_ingredient,
         crop, pest, application_date, quantity_value, quantity_unit, tank_capacity_l,
         phi_days, phi_source, verification_state, earliest_harvest_date, notes,
         is_demo, passport_token, created_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            record_id,
            req.farmer_alias,
            req.product_id,
            req.product_name,
            req.formulation,
            req.active_ingredient,
            req.crop,
            req.pest,
            req.application_date,
            req.quantity_value,
            req.quantity_unit,
            req.tank_capacity_l,
            phi_days,
            phi_source,
            req.verification_state.value,
            earliest_harvest,
            req.notes,
            1 if req.is_demo else 0,
            passport_token,
            created_at,
        ),
    )

    row = conn.execute("SELECT * FROM spray_records WHERE id = ?", (record_id,)).fetchone()
    return row_to_spray_dict(row)


def row_to_spray_dict(row: sqlite3.Row) -> dict:
    return {
        "id": row["id"],
        "farmer_alias": row["farmer_alias"],
        "product_id": row["product_id"],
        "product_name": row["product_name"],
        "formulation": row["formulation"],
        "active_ingredient": row["active_ingredient"],
        "crop": row["crop"],
        "pest": row["pest"],
        "application_date": row["application_date"],
        "quantity_value": row["quantity_value"],
        "quantity_unit": row["quantity_unit"],
        "tank_capacity_l": row["tank_capacity_l"],
        "phi_days": row["phi_days"],
        "phi_source": row["phi_source"],
        "verification_state": row["verification_state"],
        "earliest_harvest_date": row["earliest_harvest_date"],
        "notes": row["notes"],
        "is_demo": bool(row["is_demo"]),
        "passport_token": row["passport_token"],
        "created_at": row["created_at"],
    }


def list_spray_records(
    conn: sqlite3.Connection,
    include_demo: bool = True,
    only_demo: Optional[bool] = None,
) -> list[dict]:
    if only_demo is True:
        rows = conn.execute(
            "SELECT * FROM spray_records WHERE is_demo = 1 ORDER BY application_date DESC, created_at DESC"
        ).fetchall()
    elif not include_demo or only_demo is False:
        rows = conn.execute(
            "SELECT * FROM spray_records WHERE is_demo = 0 ORDER BY application_date DESC, created_at DESC"
        ).fetchall()
    else:
        rows = conn.execute(
            "SELECT * FROM spray_records ORDER BY application_date DESC, created_at DESC"
        ).fetchall()
    return [row_to_spray_dict(r) for r in rows]


def calculate_harvest_reminders(
    conn: sqlite3.Connection,
    include_demo: bool = True,
    only_demo: Optional[bool] = None,
) -> dict:
    """Compute earliest safe-looking harvest reminder per crop.

    Critical safety rules:
    - Across multiple sprays on the same crop, take the LATEST earliest_harvest_date.
    - If ANY spray record for that crop is missing verified PHI, do NOT return a definitive
      harvest date for that crop; instead list which spray record(s) require verification.
    - Keep demo and live farmer records strictly separated per crop/mode.
    """
    records = list_spray_records(conn, include_demo=include_demo, only_demo=only_demo)
    grouped: dict[tuple[str, bool], list[dict]] = {}
    for rec in records:
        key = (rec["crop"], rec["is_demo"])
        grouped.setdefault(key, []).append(rec)

    reminders = []
    for (crop, is_demo), crop_records in grouped.items():
        missing_phi_records = [
            {
                "id": r["id"],
                "product_name": r["product_name"],
                "application_date": r["application_date"],
            }
            for r in crop_records
            if r["phi_days"] is None or r["earliest_harvest_date"] is None
        ]

        if missing_phi_records:
            reminders.append(
                {
                    "crop": crop,
                    "is_demo": is_demo,
                    "status": "PHI_VERIFICATION_REQUIRED",
                    "definitive_harvest_date": None,
                    "spray_count": len(crop_records),
                    "records_requiring_verification": missing_phi_records,
                    "message_en": (
                        f"Cannot calculate a definitive harvest date for {crop}: "
                        f"{len(missing_phi_records)} spray record(s) lack a verified Pre-Harvest Interval (PHI)."
                    ),
                    "message_kn": (
                        f"{crop} ಬೆಳೆಗೆ ನಿಖರವಾದ ಕೊಯ್ಲು ದಿನಾಂಕವನ್ನು ಲೆಕ್ಕಹಾಕಲು ಸಾಧ್ಯವಿಲ್ಲ: "
                        f"{len(missing_phi_records)} ಸಿಂಪಡಣೆ ದಾಖಲೆಗಳಿಗೆ ಕಾಯುವ ಅವಧಿ (PHI) ಪರಿಶೀಲನೆ ಬಾಕಿ ಇದೆ."
                    ),
                    "disclaimer_en": SPRAY_PASSPORT_DISCLAIMER_EN,
                }
            )
        else:
            latest_record = max(crop_records, key=lambda r: r["earliest_harvest_date"])
            reminders.append(
                {
                    "crop": crop,
                    "is_demo": is_demo,
                    "status": "CALCULATED",
                    "definitive_harvest_date": latest_record["earliest_harvest_date"],
                    "controlling_spray_id": latest_record["id"],
                    "controlling_product": latest_record["product_name"],
                    "controlling_phi_days": latest_record["phi_days"],
                    "spray_count": len(crop_records),
                    "records_requiring_verification": [],
                    "message_en": (
                        f"Earliest harvest date based on verified PHI ({latest_record['phi_days']} days from "
                        f"{latest_record['application_date']}): {latest_record['earliest_harvest_date']}."
                    ),
                    "message_kn": (
                        f"ಪರಿಶೀಲಿತ ಕಾಯುವ ಅವಧಿ ({latest_record['phi_days']} ದಿನಗಳು, ಸಿಂಪಡಣೆ ದಿನಾಂಕ {latest_record['application_date']}) "
                        f"ಪ್ರಕಾರ ಅತ್ಯಂತ ಮುಂಚಿತ ಕೊಯ್ಲು ದಿನಾಂಕ: {latest_record['earliest_harvest_date']}."
                    ),
                    "disclaimer_en": SPRAY_PASSPORT_DISCLAIMER_EN,
                }
            )

    return {
        "reminders": reminders,
        "disclaimer_en": SPRAY_PASSPORT_DISCLAIMER_EN,
        "disclaimer_kn": SPRAY_PASSPORT_DISCLAIMER_KN,
    }


def get_spray_passport(conn: sqlite3.Connection, record_or_token: str) -> Optional[dict]:
    row = conn.execute(
        "SELECT * FROM spray_records WHERE id = ? OR passport_token = ?",
        (record_or_token, record_or_token),
    ).fetchone()
    if row is None:
        return None
    rec = row_to_spray_dict(row)
    # Privacy-conscious: omit farmer_alias/notes if personal, expose only non-personal agronomic summary
    return {
        "passport_id": rec["passport_token"],
        "record_id": rec["id"],
        "is_demo": rec["is_demo"],
        "product": f"{rec['product_name']} ({rec['formulation']})",
        "active_ingredient": rec["active_ingredient"],
        "crop": rec["crop"],
        "pest": rec["pest"],
        "application_date": rec["application_date"],
        "dosage_applied": f"{rec['quantity_value']} {rec['quantity_unit']}",
        "verified_phi_days": rec["phi_days"],
        "phi_source": rec["phi_source"],
        "earliest_harvest_date": rec["earliest_harvest_date"],
        "verification_status": rec["verification_state"],
        "disclaimer_en": SPRAY_PASSPORT_DISCLAIMER_EN,
        "disclaimer_kn": SPRAY_PASSPORT_DISCLAIMER_KN,
        "generated_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
    }
