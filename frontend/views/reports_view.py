"""Downloadable PDF athlete performance report generation view."""

from typing import Any

import streamlit as st

from frontend.api_client import APIClient, BackendAPIError


def render_reports_view(client: APIClient, athlete: dict[str, Any]) -> None:
    """Generate and download a professional PDF performance report."""
    st.header(f"PDF Performance Report — {athlete['name']}")
    st.markdown(
        """
        The generated PDF report compiles:
        - Athlete profile, baseline weight/BMI, and goal progress
        - Lifestyle, sleep, hydration, and nutrition analysis (with medical disclaimer)
        - Statistical trends, risk flags, and Matplotlib visual trend charts
        - Latest Cerebras AI recommendations & improvement roadmap (if generated)
        - Weekly training routine & Coach observations
        """
    )

    if st.button("Generate Downloadable PDF Report", type="primary"):
        try:
            with st.spinner("Rendering charts and compiling PDF report..."):
                pdf_bytes = client.download_pdf_report(athlete["id"])
            st.session_state[f"pdf_bytes_{athlete['id']}"] = pdf_bytes
            st.success("PDF report compiled and ready to download!")
        except BackendAPIError as exc:
            st.error(exc.detail)

    cached_pdf = st.session_state.get(f"pdf_bytes_{athlete['id']}")
    if cached_pdf:
        safe_name = athlete["name"].lower().replace(" ", "_")
        st.download_button(
            label=f"Download {athlete['name']} Performance Report (.pdf)",
            data=cached_pdf,
            file_name=f"{safe_name}_performance_report.pdf",
            mime="application/pdf",
            type="secondary",
        )
