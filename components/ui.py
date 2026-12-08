"""Small presentation helpers shared by EmmiSense pages."""
from __future__ import annotations

from typing import Any


def apply_branding(st: Any) -> None:
    st.markdown("""
    <style>
      :root { --navy:#10243A; --blue:#2374AB; --green:#21845B; --amber:#C98016; }
      .stApp { background:#F5F8FB; color:#152536; }
      [data-testid="stSidebar"] { background:#10243A; }
      [data-testid="stSidebar"] * { color:#F4F7FA !important; }
      [data-testid="stSidebar"] a[aria-current="page"] { background:#1F3D59; border-radius:8px; }
      .brand-mark { color:#FFFFFF; font-size:1.2rem; font-weight:800; letter-spacing:.12em; }
      .brand-sub { color:#9FB4C8; font-size:.62rem; letter-spacing:.12em; margin-top:2px; }
      .page-kicker { color:#2374AB; font-size:.75rem; font-weight:700; letter-spacing:.11em; text-transform:uppercase; }
      .page-description { color:#54677A; margin-top:-.45rem; }
      div[data-testid="stMetric"] { background:#FFFFFF; border:1px solid #E0E7EE; padding:14px 16px; border-radius:12px; }
      div[data-testid="stForm"] { background:#FFFFFF; border:1px solid #E0E7EE; border-radius:12px; padding:18px; }
      .status-note { background:#EAF1F7; border-left:4px solid #2374AB; padding:12px 16px; border-radius:4px; }
    </style>
    """, unsafe_allow_html=True)


def page_header(st: Any, title: str, description: str, section: str = "EMMISENSE") -> None:
    st.markdown(f"<div class='page-kicker'>{section}</div>", unsafe_allow_html=True)
    st.title(title)
    st.markdown(f"<div class='page-description'>{description}</div>", unsafe_allow_html=True)


def unavailable(st: Any, message: str) -> None:
    st.warning(message)


def provenance(st: Any, label: str, source: str | None = None) -> None:
    st.caption(f"Source / status: {label}" + (f" · {source}" if source else ""))
