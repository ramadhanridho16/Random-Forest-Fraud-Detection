# Fraud Detection Django App

Project ini mengubah data dari `dataset/fraud_system_full.json` menjadi tabel SQLite melalui Django, lalu menampilkan halaman dashboard, payroll, procurement, dan detail karyawan.

## Langkah menjalankan

1. Buat virtual environment:

```powershell
python -m venv .venv
```

2. Aktifkan virtual environment:

```powershell
.venv\Scripts\Activate.ps1
```

3. Install dependency:

```powershell
pip install -r requirements.txt
```

4. Buat migration dari model:

```powershell
python manage.py makemigrations
```

5. Jalankan migrasi:

```powershell
python manage.py migrate
```

6. Import JSON ke SQLite:

```powershell
python manage.py import_fraud_json
```

7. Jalankan server:

```powershell
python manage.py runserver
```

## Halaman yang tersedia

- `/` dashboard ringkasan
- `/employees/` daftar karyawan
- `/payroll/` daftar payroll
- `/procurement/` daftar procurement
- `/admin/` panel admin Django

## Catatan

- Database default menggunakan `db.sqlite3`
- Path dataset mengikuti `.env` melalui `DATASET_JSON_PATH`
- Jika ingin membuat admin user:

```powershell
python manage.py createsuperuser
```
