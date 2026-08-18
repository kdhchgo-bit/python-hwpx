---
name: convert-hwpx
description: Convert structured A4 HTML, QBS executive summaries, complex tables, and SVG diagrams into high-fidelity Hancom HWPX documents without formatting breakage or page overflow using python-hwpx and Edge rasterization harness.
---

# Convert HTML to HWPX (`/convert-hwpx`)

HTML 보고서 및 QBS A4 문서를 서식 깨짐과 페이지 밀림 없이 한컴 HWPX(KS X 6101 표준) 문서로 정밀 변환하는 전용 하네스 스킬입니다.

## 핵심 기능

1. **A4 정밀 규격 및 여백 자동 매핑**:
   - KS X 6101 / 한컴 OWPML 표준 A4 세로 규격 (`width: 59,528`, `height: 84,186` HWPUNIT, 상하좌우 여백 6mm=`1,701` HWPUNIT) 적용
   - 인쇄 가능 너비 198mm(`56,126 HWPUNIT`)에 맞춰 다단(Grid/Flex) 및 전폭 표의 열 너비 자동 계산
2. **수직 오버플로우 방지 (1페이지-1토픽 예산 관리)**:
   - `python-hwpx`의 기본 행 높이(3,600 HWPUNIT) 팽창을 방지하고 행별 1,000~1,100 HWPUNIT(약 3.5~4mm)으로 슬림화
   - 표 사이 앵커 단락 줄간격 및 여백을 0으로 압축하여 불필요한 단락 갭 제거
3. **SVG 벡터 다이어그램 고해상도 변환**:
   - 웹 표준 `<svg>`를 Headless Edge(3x 해상도)로 무손실 래스터라이징 후 칼럼 폭에 맞춰 HWPX 바이너리(`BinData`)로 자동 삽입
4. **한컴오피스 엔진 검증**:
   - `hwpx-local`과 연계하여 네이티브 Hwp.exe 무결성 검증 및 PDF 내보내기를 통한 레이아웃 검증 지원

## 실행 방법

### 1. CLI 변환 실행

```bash
python src/hwpx/harness/html_to_hwpx.py --input "경로/문서.html" --output "경로/문서.hwpx"
```

### 2. Python 라이브러리 연동

```python
from hwpx.harness import HtmlToHwpxConverter

converter = HtmlToHwpxConverter(
    html_path="document.html",
    output_hwpx_path="document.hwpx",
    scale_factor=3
)
converter.convert()
```
