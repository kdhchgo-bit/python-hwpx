"""Example: Convert A4 QBS HTML to HWPX without formatting breakage."""

import os
from hwpx.harness import HtmlToHwpxConverter

def main():
    sample_html = r"D:\공유방\(기타)\금강, 영섬 유역 입상활성탄 재생시설 도입사업 기본 및 실시설계\02_기초자료\입상활성탄_재생시설_제안포인트_QBS_A4_수정.html"
    output_hwpx = r"D:\공유방\(기타)\금강, 영섬 유역 입상활성탄 재생시설 도입사업 기본 및 실시설계\02_기초자료\입상활성탄_재생시설_제안포인트_QBS_A4_수정.hwpx"
    
    if not os.path.exists(sample_html):
        print(f"Sample HTML not found: {sample_html}")
        return
        
    converter = HtmlToHwpxConverter(
        html_path=sample_html,
        output_hwpx_path=output_hwpx,
        scale_factor=3
    )
    res = converter.convert()
    print(f"Successfully converted to HWPX: {res}")

if __name__ == "__main__":
    main()
