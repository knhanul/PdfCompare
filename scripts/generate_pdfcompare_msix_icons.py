#!/usr/bin/env python3
"""Generate PDFCompare MSIX targetsize/unplated icons without overwriting existing base assets.

Example:
  python generate_pdfcompare_msix_icons.py --package-dir E:\\Pjt\\PdfCompare\\dist\\PDFCompare
  python generate_pdfcompare_msix_icons.py --package-dir E:\\Pjt\\PdfCompare\\dist\\PDFCompare --light-image C:\\icons\\logo_light.png
"""
import argparse
from pathlib import Path
from PIL import Image, ImageOps

SIZES = (16, 20, 24, 30, 32, 36, 40, 48, 60, 64, 72, 80, 96, 256)


def load_transparent(path: Path) -> Image.Image:
    if not path.is_file():
        raise SystemExit(f"원본 이미지가 없습니다: {path}")
    with Image.open(path) as img:
        image = img.convert("RGBA")
    if image.getchannel("A").getextrema()[0] == 255:
        raise SystemExit(
            f"투명 픽셀이 없는 이미지입니다: {path}\n"
            "원본 배경을 지운 RGBA PNG를 사용하세요."
        )
    corners = (
        image.getpixel((0, 0))[3],
        image.getpixel((image.width-1, 0))[3],
        image.getpixel((0, image.height-1))[3],
        image.getpixel((image.width-1, image.height-1))[3],
    )
    if any(a != 0 for a in corners):
        print(f"경고: 이미지 모서리가 완전히 투명하지 않습니다: {path}")
    return image


def render_square(source: Image.Image, size: int) -> Image.Image:
    rendered = ImageOps.contain(source, (size, size), method=Image.Resampling.LANCZOS)
    canvas = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    canvas.alpha_composite(rendered, ((size-rendered.width)//2, (size-rendered.height)//2))
    return canvas


def main():
    parser = argparse.ArgumentParser(description="PDFCompare MSIX 투명 아이콘 생성")
    parser.add_argument("--package-dir", type=Path, required=True, help="AppxManifest.xml이 있는 폴더")
    parser.add_argument("--source", type=Path, default=None, help="기본 아이콘 경로 (기본: Assets/posid_logo_512.png)")
    parser.add_argument("--light-image", type=Path, default=None, help="밝은 테마용 별도 투명 PNG")
    parser.add_argument("--force", action="store_true", help="기존 targetsize PNG가 있을 경우 덮어쓰기")
    args = parser.parse_args()

    root = args.package_dir.expanduser().resolve()
    manifest = root / "AppxManifest.xml"
    assets = root / "Assets"
    if not manifest.is_file() or not assets.is_dir():
        raise SystemExit(f"MSIX 폴더가 아닙니다 (AppxManifest.xml/Assets 확인): {root}")

    source_path = args.source or (assets / "posid_logo_512.png")
    dark = load_transparent(source_path)
    light = load_transparent(args.light_image) if args.light_image else dark

    variants = (
        ("", dark),
        ("_altform-unplated", dark),
        ("_altform-lightunplated", light),
    )
    created = skipped = 0
    for size in SIZES:
        for suffix, img in variants:
            path = assets / f"Square44x44Logo.targetsize-{size}{suffix}.png"
            if path.exists() and not args.force:
                skipped += 1
                continue
            render_square(img, size).save(path, optimize=True)
            created += 1
    print(f"완료: 생성/갱신 {created}개, 기존 파일 유지 {skipped}개 -> {assets}")
    print("주의: 매니페스트 BackgroundColor=transparent로 수정하고, resources.pri 갱신 및 MSIX 재패키징이 필요합니다.")
    if args.light_image is None:
        print("참고: 밝은 테마에도 동일한 로고를 사용했습니다. 명도 대비가 낮으면 --light-image를 지정하세요.")


if __name__ == "__main__":
    main()
