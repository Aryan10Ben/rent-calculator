import io
import csv
from fpdf import FPDF
from openpyxl import Workbook

def safe_cell(value):
    if isinstance(value, str) and (value.startswith(("\t", "\r", "\n")) or value.lstrip().startswith(("=", "+", "-", "@"))):
        return "'" + value
    return value

def pdf_text(value):
    # Built-in PDF fonts are Latin-1 only; replace unsupported glyphs safely.
    return str(value).encode("latin-1", "replace").decode("latin-1")

def generate_pdf(calc, roommates):
    pdf = FPDF()
    pdf.add_page()
    pdf.set_font("Arial", size=16, style='B')
    pdf.cell(200, 10, txt=f"Rent Split Breakdown", ln=True, align='C')
    pdf.set_font("Arial", size=12)
    pdf.cell(200, 10, txt=f"Date: {calc.created_at.strftime('%Y-%m-%d %H:%M')}", ln=True, align='C')
    pdf.ln(10)
    
    pdf.set_font("Arial", size=14, style='B')
    pdf.cell(200, 10, txt=f"Total Amount: INR {calc.total_rent:.2f}", ln=True)
    pdf.set_font("Arial", size=12)
    pdf.cell(200, 10, txt=f"Split Mode: {calc.split_mode.title()}", ln=True)
    pdf.ln(5)
    
    pdf.set_font("Arial", size=14, style='B')
    pdf.cell(200, 10, txt="Roommates Breakdown:", ln=True)
    pdf.set_font("Arial", size=12)
    
    for r in roommates:
        pdf.cell(200, 8, txt=f"- {pdf_text(r.name)}: INR {r.total_owed:.2f}" + (f" ({r.split_percentage}%)" if calc.split_mode != 'equal' else ""), ln=True)
        
    return io.BytesIO(bytes(pdf.output()))

def generate_excel(calc, roommates, expenses):
    wb = Workbook()
    ws = wb.active
    ws.title = "Rent Breakdown"
    
    # Overview
    ws.append(["Rent Split Breakdown"])
    ws.append(["Date", calc.created_at.strftime('%Y-%m-%d %H:%M')])
    ws.append(["Total Amount", calc.total_rent])
    ws.append(["Split Mode", calc.split_mode.title()])
    ws.append([])
    
    # Expenses
    ws.append(["Expenses"])
    ws.append(["Label", "Amount", "Split Equally"])
    for e in expenses:
        ws.append([safe_cell(e.label), e.amount, "Yes" if e.split_equally else "No"])
    ws.append([])
    
    # Roommates
    ws.append(["Roommates Owed"])
    ws.append(["Name", "Percentage", "Total Owed"])
    for r in roommates:
        ws.append([safe_cell(r.name), f"{r.split_percentage}%" if calc.split_mode != 'equal' else "Equal", r.total_owed])
        
    out = io.BytesIO()
    wb.save(out)
    out.seek(0)
    return out

def generate_tableau_csv(calculations):
    """
    Flattens the data for Tableau:
    Calc ID, Date, Total Rent, Split Mode, Roommate Name, Total Owed, Expense Label, Expense Amount
    We will just provide a simple flattened view: each row is a roommate in a calculation.
    """
    out = io.StringIO()
    writer = csv.writer(out)
    writer.writerow(["Calculation ID", "Date", "Split Mode", "Total Rent", "Roommate", "Percentage", "Total Owed"])
    
    for c in calculations:
        for r in c.roommates:
            writer.writerow([
                c.id,
                c.created_at.strftime('%Y-%m-%d %H:%M:%S'),
                c.split_mode,
                c.total_rent,
                safe_cell(r.name),
                r.split_percentage if c.split_mode != 'equal' else (100.0 / len(c.roommates)),
                r.total_owed
            ])
            
    res = io.BytesIO(out.getvalue().encode('utf-8'))
    return res
