# 💰 Personal Expense Tracker — Desktop App (Python + Tkinter)

## 🚀 How to Run

### Requirements
- Python 3.10+

### Setup & Run
```bash
# 1. Navigate to this folder
cd expense-tracker

# 2. No extra installs needed — uses built-in Tkinter + SQLite
python app.py
```

## 🎯 Features
- Add / Delete transactions (income or expense)
- Categories: Food, Transport, Salary, etc.
- Filter by type (income/expense) + keyword search
- Live balance summary (income / expense / balance)
- Export transactions to CSV
- Import transactions from CSV
- Data stored locally in `expenses.db` (SQLite)

## 📁 File Structure
```
expense-tracker/
├── app.py          ← Main application (run this)
└── expenses.db     ← Auto-created SQLite database
```

## 💡 Tips
- Date format: YYYY-MM-DD (e.g. 2025-04-01)
- Amount: numbers only (e.g. 1500.50)
- Click a row in the table, then press "Delete" to remove it
- CSV import format: date, type, category, amount, payment_method, note
