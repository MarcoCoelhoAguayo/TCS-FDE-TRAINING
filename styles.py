"""IT Support styling inspired by the PDF activity's sidebar and chat cards."""

CSS = """
<style>
.stApp { background: #0c1220; color: #e5edf7; }
[data-testid="stSidebar"] { background: #111d30; border-right: 1px solid #26354d; }
.block-container { max-width: 1050px; padding-top: 2.4rem; }
.desk-header { padding: 1.6rem 1.8rem; margin-bottom: 1.5rem;
    background: linear-gradient(120deg, #15385b, #17233b);
    border: 1px solid #2e5377; border-radius: 16px; }
.desk-header .eyebrow { color: #73dacd; font-size: .9rem; letter-spacing: .09em; }
.desk-header h1 { color: #f1f7ff; font-size: 2rem; padding: .45rem 0; margin: 0; }
.desk-header p { color: #c6d6e9; margin: 0; font-size: 1rem; }
[data-testid="stChatMessage"] { background: #17253b; border: 1px solid #2b405b;
    border-radius: 12px; margin: .8rem 0; padding: 1.15rem; }
[data-testid="stChatMessage"] p { font-size: 1rem; }
[data-testid="stMetric"] { background: #142238; border: 1px solid #293c58;
    padding: .8rem 1rem; border-radius: 10px; }
.stButton > button[kind="primary"] { background: #147d8b; border-color: #2799a6; }
[data-testid="stCaptionContainer"] { color: #bacbdf; }
</style>
"""

HEADER = """
<div class="desk-header">
  <div class="eyebrow">SERVICE DESK · IT SUPPORT</div>
  <h1>Your IT support desk</h1>
  <p>Troubleshoot a problem, find guidance, or open a support ticket.</p>
</div>
"""
