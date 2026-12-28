"""Open the workbook in Excel (Windows COM), recalculate, save cached values, and
return the headline metrics so tests can compare them with the Python model."""
import os

CELLS = {"debt": "B37", "min_dscr_p50": "B39", "avg_dscr_p50": "B40", "min_dscr_p90": "B41",
         "llcr": "B42", "equity_irr": "B43", "gearing": "B44"}

def excel_metrics(path="outputs/irish_wind_pf_model.xlsx"):
    import win32com.client as win32
    xl = win32.DispatchEx("Excel.Application"); xl.Visible = False; xl.DisplayAlerts = False
    try:
        wb = xl.Workbooks.Open(os.path.abspath(path))
        xl.Iteration = True; xl.MaxIterations = 1000; xl.MaxChange = 1e-9
        sw = wb.Worksheets("Inputs").Range("B28")   # circularity switch
        sw.Value = 0; xl.CalculateFull()
        sw.Value = 1
        for _ in range(5):
            xl.CalculateFull()
        ws = wb.Worksheets("CashFlow")
        out = {k: ws.Range(c).Value for k, c in CELLS.items()}
        out["closing_balance_end_tenor"] = ws.Range("P29").Value   # year 14 = column P
        wb.Save(); wb.Close()
        return out
    finally:
        xl.Quit()

if __name__ == "__main__":
    print(excel_metrics())
