"""G3 QA: final QC suite on the preview + a stills sheet. In the container from /app."""
import sys
from pathlib import Path
P = Path(__file__).parent
sys.path.insert(0, str(P.parents[2]))
from exposit import qc_final
mp4 = P / "preview-g3.mp4"
ch = qc_final.run(str(mp4), expect=dict(w=1920, h=1080, fps=30, duration=127.5), long_form=False)
(P / "out" / "qc-report.md").write_text(qc_final.report_md(ch), encoding="utf-8")
print(qc_final.report_md(ch))
