from app.calc.base import DesignAdapter, DesignInput, DesignResult, FormulaTrace


class MetcalfEddyAdapter(DesignAdapter):
    standard_id = "metcalf_eddy"
    name_fa = "Metcalf & Eddy"
    name_en = "Metcalf & Eddy — Wastewater Engineering"
    maturity = "placeholder"

    def run(self, data: DesignInput) -> DesignResult:
        trace = FormulaTrace(
            formula_id="me.asp.placeholder",
            name="جایگاه Metcalf & Eddy",
            equation="—",
            reference="Metcalf & Eddy, Wastewater Engineering",
            edition="registered for v0.3",
            assumptions="Adapter contract only in v0.1",
            units_in={},
            units_out={},
            inputs={"capacity_m3_d": data.capacity_m3_d},
            outputs={},
            status="placeholder",
            reference_id="metcalf_eddy_5e_2014",
            method_kind="placeholder",
            implementation_status="planned",
        )
        return DesignResult(
            standard_id=self.standard_id,
            status="placeholder",
            message="آداپتر Metcalf & Eddy ثبت شده است و در نسخه ۰.۳ تکمیل می‌شود.",
            unit_results={},
            traces=[trace],
        )
