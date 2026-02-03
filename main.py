#!/usr/bin/env python3
"""
Simple To-Do List CLI

Fitur:
- Tambah tugas (nama tugas, mata pelajaran, deadline)
- Hapus tugas
- Edit tugas
- Simpan & muat dari `tasks.json`
- Mark selesai, cari, urutkan berdasarkan deadline
- Ekspor CSV dan backup otomatis

Jalankan: python main.py
"""
from __future__ import annotations

import csv
import json
from dataclasses import dataclass, asdict
from datetime import datetime
from pathlib import Path
from typing import List, Optional

DATA_FILE = Path("tasks.json")
BACKUP_DIR = Path("backups")
DATE_FORMAT = "%Y-%m-%d"


@dataclass
class Task:
    id: int
    name: str
    subject: str
    deadline: Optional[str] = None  # stored as YYYY-MM-DD
    done: bool = False

    def deadline_obj(self):
        if not self.deadline:
            return None
        try:
            return datetime.strptime(self.deadline, DATE_FORMAT)
        except ValueError:
            return None


def load_tasks() -> List[Task]:
    if not DATA_FILE.exists():
        return []
    with DATA_FILE.open("r", encoding="utf-8") as f:
        raw = json.load(f)
    tasks = [Task(**t) for t in raw]
    return tasks


def save_tasks(tasks: List[Task]):
    DATA_FILE.write_text(json.dumps([asdict(t) for t in tasks], ensure_ascii=False, indent=2), encoding="utf-8")


def backup_tasks(tasks: List[Task]):
    BACKUP_DIR.mkdir(exist_ok=True)
    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    path = BACKUP_DIR / f"tasks_backup_{stamp}.json"
    path.write_text(json.dumps([asdict(t) for t in tasks], ensure_ascii=False, indent=2), encoding="utf-8")


def next_id(tasks: List[Task]) -> int:
    return max([t.id for t in tasks], default=0) + 1


def ask(prompt: str, default: Optional[str] = None) -> str:
    if default:
        val = input(f"{prompt} [{default}]: ")
        return val.strip() or default
    return input(f"{prompt}: ").strip()


def parse_date(s: str) -> Optional[str]:
    s = s.strip()
    if not s:
        return None
    try:
        dt = datetime.strptime(s, DATE_FORMAT)
        return dt.strftime(DATE_FORMAT)
    except ValueError:
        print(f"Format tanggal salah. Gunakan {DATE_FORMAT} (contoh: 2026-02-03).")
        return None


def add_task(tasks: List[Task]):
    name = ask("Nama tugas")
    if not name:
        print("Nama tugas tidak boleh kosong.")
        return
    subject = ask("Mata pelajaran")
    while True:
        d = ask(f"Deadline ({DATE_FORMAT}) — kosongkan jika tidak ada")
        parsed = parse_date(d) if d else None
        if d and parsed is None:
            continue
        deadline = parsed
        break
    t = Task(id=next_id(tasks), name=name, subject=subject, deadline=deadline)
    tasks.append(t)
    save_tasks(tasks)
    backup_tasks(tasks)
    print("Tugas ditambahkan dan disimpan.")


def list_tasks(tasks: List[Task], show_all: bool = True):
    if not tasks:
        print("Daftar tugas kosong.")
        return
    rows = []
    for t in tasks:
        status = "✓" if t.done else " "
        dl = t.deadline or "-"
        rows.append((t.id, status, dl, t.name, t.subject))
    rows.sort(key=lambda r: (r[2] == "-", r[2] if r[2] != "-" else "9999-99-99", r[0]))
    print("ID | ☐ | Deadline    | Nama tugas — Mata pelajaran")
    print("---+---+-------------+---------------------------")
    for r in rows:
        print(f"{r[0]:<2} | {r[1]} | {r[2]:<11} | {r[3]} — {r[4]}")


def find_task(tasks: List[Task], tid: int) -> Optional[Task]:
    for t in tasks:
        if t.id == tid:
            return t
    return None


def delete_task(tasks: List[Task]):
    try:
        tid = int(ask("ID tugas yang akan dihapus"))
    except ValueError:
        print("ID harus angka.")
        return
    t = find_task(tasks, tid)
    if not t:
        print("Tugas tidak ditemukan.")
        return
    tasks.remove(t)
    save_tasks(tasks)
    backup_tasks(tasks)
    print("Tugas dihapus.")


def edit_task(tasks: List[Task]):
    try:
        tid = int(ask("ID tugas yang akan diedit"))
    except ValueError:
        print("ID harus angka.")
        return
    t = find_task(tasks, tid)
    if not t:
        print("Tugas tidak ditemukan.")
        return
    t.name = ask("Nama tugas", t.name)
    t.subject = ask("Mata pelajaran", t.subject)
    while True:
        d = ask(f"Deadline ({DATE_FORMAT}) — kosongkan untuk hapus", t.deadline or "")
        parsed = parse_date(d) if d else None
        if d and parsed is None:
            continue
        t.deadline = parsed
        break
    save_tasks(tasks)
    backup_tasks(tasks)
    print("Tugas diperbarui.")


def mark_done(tasks: List[Task], done: bool = True):
    try:
        tid = int(ask("ID tugas"))
    except ValueError:
        print("ID harus angka.")
        return
    t = find_task(tasks, tid)
    if not t:
        print("Tugas tidak ditemukan.")
        return
    t.done = done
    save_tasks(tasks)
    print("Status tugas diperbarui.")


def search_tasks(tasks: List[Task]):
    q = ask("Kata kunci pencarian (nama/mata pelajaran)")
    qlow = q.lower()
    found = [t for t in tasks if qlow in t.name.lower() or qlow in t.subject.lower()]
    if not found:
        print("Tidak ditemukan.")
        return
    list_tasks(found)


def export_csv(tasks: List[Task]):
    path = ask("Nama file CSV output", "tasks_export.csv")
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["id", "name", "subject", "deadline", "done"])
        for t in tasks:
            w.writerow([t.id, t.name, t.subject, t.deadline or "", t.done])
    print(f"Diekspor ke {path}")


def import_json(tasks: List[Task]):
    path = ask("Path file JSON untuk diimport")
    p = Path(path)
    if not p.exists():
        print("File tidak ditemukan.")
        return
    with p.open("r", encoding="utf-8") as f:
        raw = json.load(f)
    imported = [Task(**t) for t in raw]
    # Reassign ids to avoid collision
    base = next_id(tasks) - 1
    for i, t in enumerate(imported, start=1):
        t.id = base + i
        tasks.append(t)
    save_tasks(tasks)
    print(f"Diimport {len(imported)} tugas dari {path}")


def show_menu():
    print("\n=== To-Do List — Menu ===")
    print("1. Tambah tugas")
    print("2. Daftar tugas")
    print("3. Edit tugas")
    print("4. Hapus tugas")
    print("5. Tandai selesai")
    print("6. Tandai belum selesai")
    print("7. Cari tugas")
    print("8. Ekspor CSV")
    print("9. Import JSON")
    print("0. Keluar")


def main():
    tasks = load_tasks()
    while True:
        show_menu()
        cmd = ask("Pilih (angka)")
        if cmd == "1":
            add_task(tasks)
        elif cmd == "2":
            list_tasks(tasks)
        elif cmd == "3":
            edit_task(tasks)
        elif cmd == "4":
            delete_task(tasks)
        elif cmd == "5":
            mark_done(tasks, True)
        elif cmd == "6":
            mark_done(tasks, False)
        elif cmd == "7":
            search_tasks(tasks)
        elif cmd == "8":
            export_csv(tasks)
        elif cmd == "9":
            import_json(tasks)
        elif cmd == "0":
            print("Sampai jumpa!")
            break
        else:
            print("Pilihan tidak dikenali.")


if __name__ == "__main__":
    main()
