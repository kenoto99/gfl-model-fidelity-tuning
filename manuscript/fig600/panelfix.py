"""Move panel titles of the form "(a) description" to a bare "(a)" label below the panel (under the x label)."""
import re, matplotlib.pyplot as plt
from matplotlib.figure import Figure
_orig = Figure.savefig
def _fix(fig):
    for ax in fig.axes:
        t = ax.get_title()
        m = re.match(r"^\((\w)\)", t.strip())
        if m:
            ax.set_title("")
            xl = ax.get_xlabel()
            ax.set_xlabel((xl + "\n" if xl else "") + "(%s)" % m.group(1))
def _savefig(self, *a, **k):
    _fix(self); return _orig(self, *a, **k)
Figure.savefig = _savefig
