from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
LAYOUT = ROOT / "frontend/app/layout.tsx"


def test_layout_has_no_remote_font_dependency() -> None:
    content = LAYOUT.read_text(encoding="utf-8-sig")

    forbidden = (
        "next/font/google",
        "fonts.googleapis.com",
        "Geist(",
        "Geist_Mono(",
    )

    for marker in forbidden:
        assert marker not in content, marker

    required = (
        "--font-geist-sans",
        "--font-geist-mono",
        "Segoe UI",
        "Cascadia Code",
        "EngineeringToaster",
        "platformFontVariables",
    )

    for marker in required:
        assert marker in content, marker


if __name__ == "__main__":
    test_layout_has_no_remote_font_dependency()
    print("FRONTEND_OFFLINE_FONT_CONTRACT_OK")
