"""Render the logo into the files the Windows build needs. Run by hand after
changing a logo SVG (needs Playwright with Chromium and Pillow), the outputs
are committed:

  igel-mcp.ico            exes, MSI, Programs and Features (16 to 256 px)
  igel-mcp-256.png        README
  igel-mcp-64.png         setup.exe welcome page
  wix-banner.bmp          MSI dialogs, top banner 493x58
  wix-dialog.bmp          MSI welcome and finish pages 493x312
"""
import asyncio
import io
from pathlib import Path

from PIL import Image
from playwright.async_api import async_playwright

HERE = Path(__file__).parent
BIG, SMALL = (HERE / "igel-mcp.svg").read_text(), (HERE / "igel-mcp-small.svg").read_text()
BLUE, BG, DOT, TEXT, MUTED = "#0056b2", "#f8fafc", "#e1e6ed", "#1c1e26", "#656d76"


async def shot(page, html: str, w: int, h: int) -> Image.Image:
    await page.set_viewport_size({"width": w, "height": h})
    await page.set_content(f"<html><body style='margin:0;background:transparent'>{html}</body></html>")
    png = await page.screenshot(omit_background=True, clip={"x": 0, "y": 0, "width": w, "height": h})
    return Image.open(io.BytesIO(png)).convert("RGBA")


def svg(src: str, size: int) -> str:
    return src.replace('width="64" height="64"', f'width="{size}" height="{size}"').replace(
        'width="16" height="16"', f'width="{size}" height="{size}"')


async def main() -> None:
    async with async_playwright() as p:
        b = await p.chromium.launch()
        page = await b.new_page()
        icons = [await shot(page, svg(SMALL if s <= 24 else BIG, s), s, s) for s in (16, 20, 24, 32, 40, 48, 64, 256)]
        icons[-1].save(HERE / "igel-mcp.ico", sizes=[i.size for i in icons], append_images=icons[:-1])
        icons[-1].save(HERE / "igel-mcp-256.png", optimize=True)
        icons[-2].save(HERE / "igel-mcp-64.png", optimize=True)
        dots = f"background-color:{BG};background-image:radial-gradient({DOT} 1px,transparent 1px);background-size:12px 12px"
        banner = (f"<div style='width:493px;height:58px;background:#fff;border-top:4px solid {BLUE};box-sizing:border-box;"
                  f"position:relative'><div style='position:absolute;right:12px;top:7px'>{svg(BIG, 40)}</div></div>")
        dialog = (f"<div style='width:493px;height:312px;background:#fff;position:relative'>"
                  f"<div style='position:absolute;left:0;top:0;width:164px;height:312px;{dots};border-top:4px solid {BLUE};"
                  f"box-sizing:border-box;font-family:Segoe UI,Arial,sans-serif'>"
                  f"<div style='margin:28px 0 0 24px'>{svg(BIG, 72)}</div>"
                  f"<div style='margin:14px 0 0 24px;font-size:20px;font-weight:700;color:{TEXT}'>igel-mcp</div>"
                  f"<div style='margin:4px 24px 0 24px;font-size:12px;color:{MUTED};line-height:1.35'>Read-only MCP server for IGEL UMS</div>"
                  f"</div></div>")
        (await shot(page, banner, 493, 58)).convert("RGB").save(HERE / "wix-banner.bmp")
        (await shot(page, dialog, 493, 312)).convert("RGB").save(HERE / "wix-dialog.bmp")
        await b.close()


asyncio.run(main())
