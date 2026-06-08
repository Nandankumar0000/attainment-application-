# VTU Attainment Application

A complete web-based attainment tracking system for VTU faculty — tracks CO, PO, and PSO attainment with marks entry, CO-PO mapping, and export to Excel/PDF.

## Features
- Faculty login system (register / login / logout)
- Course management (add, view, delete)
- CO definition (CO1–CO6)
- Student enrollment
- Marks entry (CIE1, CIE2, CIE3, SEE) per CO per student
- CO-PO-PSO mapping (level 1/2/3)
- Automatic attainment calculation (VTU method)
- Attainment report with level badges and bar charts
- Export to Excel (.xlsx) and PDF

## Setup

### 1. Install Python packages
```bash
pip install -r requirements.txt
```

### 2. Setup MySQL Database
```bash
mysql -u root -p < schema.sql
```

### 3. Configure DB credentials
Edit `app.py` line 9:
```python
DB = dict(host='localhost', user='root', password='YOUR_PASSWORD', database='vtu_attainment')
```

### 4. Run the app
```bash
python app.py
```

Open: http://localhost:5000

### Default Login
- Email: `admin@vtu.ac.in`
- Password: `admin123`

## Attainment Calculation Method

### CO Attainment
- **CIE**: Best 2 of 3 internal tests per CO
- **SEE**: Semester End Exam marks per CO
- **Combined**: 40% CIE + 60% SEE
- **Threshold**: Student attains CO if score ≥ 40% of max marks
- **Level**: ≥70% students attain → Level 3 | ≥60% → Level 2 | ≥50% → Level 1 | <50% → Level 0

### PO/PSO Attainment
- Weighted average of CO levels × mapping weight
- Formula: Σ(CO_level × mapping_weight) / Σ(mapping_weight)

## Project Structure
```
vtu_attainment/
├── app.py                  ← Flask application
├── schema.sql              ← MySQL database schema
├── requirements.txt
├── utils/
│   ├── attainment.py       ← CO/PO/PSO calculation logic
│   └── export.py           ← Excel + PDF export
├── templates/
│   ├── base.html
│   ├── login.html / register.html
│   ├── dashboard.html
│   ├── add_course.html / course_detail.html
│   ├── add_co.html
│   ├── students.html
│   ├── co_po_mapping.html
│   ├── marks_entry.html
│   └── attainment_report.html
└── static/
    ├── css/style.css
    └── js/main.js
```
