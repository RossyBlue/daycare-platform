"""Genera datos 100 % sintéticos (RNF05): niños, tutores, educadores y asistencia.
Uso: python scripts/generate_synthetic.py --children 200 --educators 30 --month 2026-10 --seed 42
"""
import argparse
import calendar
import csv
import random
from datetime import date, datetime, timedelta
from pathlib import Path

FIRST = ["Sofía", "Mateo", "Emma", "Liam", "Olivia", "Noah", "Ava", "Lucas", "Mía", "Ethan",
         "Isla", "Jack", "Chloe", "Leo", "Zoe", "Owen", "Nora", "Finn", "Maya", "Theo"]
LAST = ["Smith", "Tremblay", "Singh", "Wong", "Garcia", "Martin", "Brown", "Roy", "Chen", "Nguyen",
        "Patel", "Wilson", "Lee", "Morin", "Kowalski", "Silva", "Johnson", "Gagnon", "Khan", "Taylor"]
LEVELS = ["Level 1", "Level 2", "Level 3"]  # niveles de certificación de Alberta
BANDS = [("INFANT", 0, 11), ("TODDLER1", 12, 18), ("TODDLER2", 19, 35), ("PRESCH3", 36, 47), ("PRESCH4", 48, 71)]


def months_between(born: date, ref: date) -> int:
    return (ref.year - born.year) * 12 + ref.month - born.month - (1 if ref.day < born.day else 0)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--children", type=int, default=200)
    ap.add_argument("--educators", type=int, default=30)
    ap.add_argument("--month", default="2026-10")
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--out", default="data/synthetic")
    a = ap.parse_args()

    rnd = random.Random(a.seed)
    y, m = map(int, a.month.split("-"))
    ref = date(y, m, 1)
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)

    guardians, children, rooms = [], [], {}
    for i in range(1, a.children + 1):
        gid = f"G{i:04d}"
        last = rnd.choice(LAST)
        guardians.append({"guardian_id": gid, "name": f"{rnd.choice(FIRST)} {last}",
                          "email": f"familia{i}@example.invalid"})
        band = rnd.choices(BANDS, weights=[8, 10, 22, 30, 30])[0]
        age = rnd.randint(band[1], band[2])
        born = ref - timedelta(days=age * 30 + rnd.randint(0, 29))
        full_time = rnd.random() < 0.75
        days = [0, 1, 2, 3, 4] if full_time else sorted(rnd.sample(range(5), rnd.choice([2, 3])))
        children.append({"child_id": f"C{i:04d}", "first_name": rnd.choice(FIRST), "last_name": last,
                         "birth_date": born.isoformat(), "age_months": months_between(born, ref),
                         "guardian_id": gid, "band": band[0], "room": f"ROOM-{band[0]}",
                         "contract": "FULL_TIME" if full_time else "PART_TIME",
                         "contract_days": ",".join(map(str, days))})
        rooms.setdefault(band[0], 0)
        rooms[band[0]] += 1

    educators = [{"educator_id": f"E{i:03d}", "name": f"{rnd.choice(FIRST)} {rnd.choice(LAST)}",
                  "certification": rnd.choices(LEVELS, weights=[4, 4, 2])[0],
                  "room": f"ROOM-{rnd.choice(BANDS)[0]}"} for i in range(1, a.educators + 1)]

    attendance = []
    last_day = calendar.monthrange(y, m)[1]
    for d in range(1, last_day + 1):
        day = date(y, m, d)
        if day.weekday() > 4:
            continue
        for c in children:
            if str(day.weekday()) not in c["contract_days"].split(",") or rnd.random() < 0.05:
                continue
            cin = datetime.combine(day, datetime.min.time()) + timedelta(hours=7, minutes=rnd.randint(0, 120))
            cout = datetime.combine(day, datetime.min.time()) + timedelta(
                hours=15, minutes=30 + rnd.randint(0, 150))
            attendance.append({"child_id": c["child_id"], "room": c["room"], "date": day.isoformat(),
                               "check_in": cin.strftime("%H:%M"), "check_out": cout.strftime("%H:%M"),
                               "hours": round((cout - cin).seconds / 3600, 2)})

    def write(name, rows):
        with open(out / name, "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
            w.writeheader()
            w.writerows(rows)

    write("guardians.csv", guardians)
    write("children.csv", children)
    write("educators.csv", educators)
    write("attendance.csv", attendance)
    print(f"OK: {len(children)} niños, {len(educators)} educadores, {len(attendance)} registros de asistencia -> {out}")


if __name__ == "__main__":
    main()
