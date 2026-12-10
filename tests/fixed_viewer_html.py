"""The fixed sample page of the offline viewer trial.

One file shared by the trial tests and the trial dialog: the inline
formula, the block fraction and the relative note link the trial
measures, in the exact form the engine's MathML conversion emits.
"""

FIXED_HTML = (
    "<!doctype html><html lang=\"ja\"><head><meta charset=\"utf-8\">"
    "<title>t</title></head><body>\n"
    "<p>インライン <math xmlns=\"http://www.w3.org/1998/Math/MathML\">"
    "<semantics><msup><mi>x</mi><mn>2</mn></msup>"
    "<annotation encoding=\"application/x-tex\">x^2</annotation>"
    "</semantics></math> です。</p>\n"
    "<div class=\"math-block\">"
    "<math xmlns=\"http://www.w3.org/1998/Math/MathML\" display=\"block\">"
    "<semantics><mfrac><mi>a</mi><mi>b</mi></mfrac>"
    "<annotation encoding=\"application/x-tex\">\\frac{a}{b}</annotation>"
    "</semantics></math></div>\n"
    "<p><a href=\"ideas/plan.md\">計画</a></p>\n"
    "</body></html>"
)
