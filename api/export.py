import io
import csv
from fpdf import FPDF
from openpyxl import Workbook

def generate_pdf(calc, roommates):
    pdf = FPDF()
    pdf.add_page()
    pdf.set_font("Arial", size=16, style='B')
    pdf.cell(200, 10, txt=f"Rent Split Breakdown", ln=True, align='C')
    pdf.set_font("Arial", size=12)
    pdf.cell(200, 10, txt=f"Date: {calc.created_at.strftime('%Y-%m-%d %H:%M')}", ln=True, align='C')
    pdf.ln(10)
    
    pdf.set_font("Arial", size=14, style='B')
    pdf.cell(200, 10, txt=f"Total Amount: ${calc.total_rent:.2f}", ln=True)
    pdf.set_font("Arial", size=12)
    pdf.cell(200, 10, txt=f"Split Mode: {calc.split_mode.title()}", ln=True)
    pdf.ln(5)
    
    pdf.set_font("Arial", size=14, style='B')
    pdf.cell(200, 10, txt="Roommates Breakdown:", ln=True)
    pdf.set_font("Arial", size=12)
    
    for r in roommates:
        pdf.cell(200, 8, txt=f"- {r.name}: ${r.total_owed:.2f}" + (f" ({r.split_percentage}%)" if calc.split_mode == 'custom' else ""), ln=True)
        
    out = io.BytesIO()
    pdf.output(out, 'S')
    out.seek(0)
    # The 'S' output mode for fpdf2 returns a bytearray/string which we encode
    res = io.BytesIO(bytes(pdf.output(dest='S')))
    return res

def generate_excel(calc, roommates, expenses):
    wb = Workbook()
    ws = wb.active
    ws.title = "Rent Breakdown"
    
    # Overview
    ws.append(["Rent Split Breakdown"])
    ws.append(["Date", calc.created_at.strftime('%Y-%m-%d %H:%M')])
    ws.append(["Total Amount", f"${calc.total_rent:.2f}"])
    ws.append(["Split Mode", calc.split_mode.title()])
    ws.append([])
    
    # Expenses
    ws.append(["Expenses"])
    ws.append(["Label", "Amount", "Split Equally"])
    for e in expenses:
        ws.append([e.label, e.amount, "Yes" if e.split_equally else "No"])
    ws.append([])
    
    # Roommates
    ws.append(["Roommates Owed"])
    ws.append(["Name", "Percentage", "Total Owed"])
    for r in roommates:
        ws.append([r.name, f"{r.split_percentage}%" if calc.split_mode == 'custom' else "Equal", f"${r.total_owed:.2f}"])
        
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
                r.name,
                r.split_percentage if c.split_mode == 'custom' else (100.0 / len(c.roommates)),
                r.total_owed
            ])
            
    res = io.BytesIO(out.getvalue().encode('utf-8'))
    return res
