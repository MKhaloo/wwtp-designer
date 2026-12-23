from app.calc.base import DesignAdapter, DesignInput, DesignResult, FormulaTrace


class QasimAdapter(DesignAdapter):
    standard_id = "qasim"
    name_fa = "قسیم (Qasim)"
    name_en = "Qasim — Wastewater Treatment Plants"
    maturity = "placeholder"

    def run(self, data: DesignInput) -> DesignResult:
        trace = FormulaTrace(
            formula_id="qasim.asp.placeholder",
            name="جایگاه قسیم",
            equation="—",
            reference="Syed R. Qasim, Wastewater Treatment Plants",
            edition="registered for v0.4",
            assumptions="Adapter contract only in v0.1",
            units_in={},
            units_out={},
            inputs={"capacity_m3_d": data.capacity_m3_d},
            outputs={},
            status="placeholder",
            reference_id="qasim_2e_1999",
            method_kind="placeholder",
            implementation_status="planned",
        )
        return DesignResult(
            standard_id=self.standard_id,
            status="placeholder",
            message="آداپتر قسیم ثبت شده است و در نسخه ۰.۴ با مثال‌های گام‌به‌گام تکمیل می‌شود.",
            unit_results={},
            traces=[trace],
        )
