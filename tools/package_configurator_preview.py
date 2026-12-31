#!/usr/bin/env python3
"""Package only the isolated test page and its own/required existing assets."""
import argparse
from pathlib import Path
import zipfile
from build_configurator_standalone import NOTICES, build

ROOT = Path(__file__).resolve().parents[1]
FILES = [
    'tools/build_configurator_standalone.py', 'assets/favicon.png', 'assets/apple-touch-icon.png',
    *['assets/vendor/' + name for name in (*NOTICES, 'react.production.min.js',
       'react-dom.production.min.js', 'babel.min.js', 'html2pdf.bundle.min.js')],
    'assets/configurator-bass-front-geometry.js', 'tools/extract_bass_front_geometry.py',
    'assets/configurator-materials/native-v15.json', 'docs/CONFIGURATOR_DRAWING_AUDIT.md',
    *[str(p.relative_to(ROOT)) for p in sorted((ROOT/'docs/validation/v15').glob('*.jpg'))],
    *[str(p.relative_to(ROOT)) for p in sorted((ROOT/'assets/configurator-materials/native-v15').glob('*.webp'))],
    *[f'assets/configurator-front/{model}-front-reference.svg' for model in ['askr','embla']],
    'assets/configurator-materials/wood-neck-atlas-v11.webp',
    'assets/configurator-parts-renderer.js','docs/CONFIGURATOR_PARTS.md','assets/configurator-materials.js','assets/configurator-option-renderer.js','assets/configurator-bindrune-motifs.js',
    *[f'assets/configurator-materials/wood-{group}-atlas-v8.webp' for group in ['body','fretboard','top']],
    'assets/configurator-materials/prompts-v8.json','assets/configurator-materials/neck-atlas-v11.json',
    'configurator-preview.html', 'ravenforge.png',
    'assets/configurator-platforms.js', 'assets/configurator-ui.js',
    'assets/configurator-geometry.js', 'assets/configurator-preview.js',
    'assets/configurator-preview.css', 'assets/configurator-tailwind.css', 'docs/CONFIGURATOR_PREVIEW.md',
    'assets/configurator-gramr-geometry.js', 'assets/configurator-drawing-renderer.js',
    'assets/configurator-gramr-reference.svg', 'assets/configurator-materials/ash-illustrative.webp',
    'assets/configurator-materials/README.md',
    'assets/configurator-gramr-rear-reference.svg',
    'assets/configurator-bass-rear-geometry.js', 'assets/configurator-rear-renderer.js',
    'assets/configurator-rear/edda-rear-bolton-v6.webp',
    'assets/configurator-rear/embla-rear-reference.svg', 'assets/configurator-rear/askr-rear-reference.svg',
    'assets/configurator-rear/README.md',
    'assets/configurator-bindrune/README.md', 'assets/configurator-bindrune/layouts-v5.png',
    'assets/configurator-bindrune/c1.svg', 'assets/configurator-bindrune/c2.svg',
    'assets/configurator-bindrune/c3.svg', 'assets/configurator-bindrune/c4.svg',
    'Edda Prototype Design.png', 'EMBLA Prototype Design.png',
    'ASKR Prototype Design.png'
]
README = '''RavenForge 컨피규레이터 v27 검토본 / 2026-10-21

홈페이지용 컨피규레이터의 검토용 사본입니다.

실행
1. ZIP 압축을 풉니다.
2. RavenForge-Configurator-Test.html을 Chrome 또는 Edge로 엽니다.
3. 앞면·뒷면·바인드룬 이미지와 로컬 코드는 HTML에 내장되어 있습니다.
   이 HTML만 다른 폴더로 옮겨도 됩니다. 별도 서버는 필요하지 않습니다.

React / Babel / PDF 도구도 HTML에 내장되어 있어 화면과 PDF 견적에는
인터넷 연결이 필요하지 않습니다. source 폴더는 개발용 소스 사본입니다.

확인할 기능
- ETS Tuning Fork 참고 / Schaller 3D 공식 도면 외형, 주문 치수·장착 미확정 구분
- EDDA 원래 픽가드·노브 간섭 수정 유지, 컨트롤 플레이트 없음
- 픽가드 재질: 아크릴 / 알루미늄 / 우드, 기존 추가 비용 별도 견적 유지
- 미리보기 선택 색상을 바디 앞뒷면에 적용, EDDA 불투명 후면 나뭇결 제거
- ASKR #001 / EMBLA #002 원본 PDF 전면 윤곽·24프렛, GRAMR 후면 넥 경계 수정
- ASKR·EMBLA 후면 Opaque 목재 무늬 제거, 8종 독립 724×2172 텍스처 (2048×2048 미충족)
- 도면 기반 형상 / 설치 예시 / 미확정 가공 위치 구분은 CONFIGURATOR_DRAWING_AUDIT.md 참고
- 왼쪽 이미지 / 가운데 옵션 / 오른쪽 사양·가격, 모바일 빠른 이동·합계
- EDDA 픽가드 유무·재질·색상·무광/유광 선택 → 이미지·사양표·PDF (추가 비용 별도 견적)
- 픽업 선택 카드와 악기 렌더 연결, Häussel Triplebucker 실제 폴피스 배열 반영
- BassBar·Nova Custom은 카탈로그 참고 외형과 주문 커버 미확정 상태를 구분
- EMBLA·ASKR 최신 도면에서 노브 배열과 하단 스위치 줄 재배치
- ASKR 코일 스위치를 노브 아래로 이동, 킬스위치와 간격 확보
- 기존 노브 자리 얼룩 없는 연속된 바디 목재·색상·명암
- 바디 외곽을 따르는 앞뒤 버스트, GRAMR 픽가드 우측 상단 킬스위치
- 헤드 논 매칭 내추럴, 넥 내추럴/바디 매칭 (매칭 추가 가격은 별도 견적)
- EDDA / EMBLA / ASKR / GRAMR 전환
- 바디·탑·지판 색조, 색상표·색상 선택기, 하드웨어 색상
- 확대 없는 전체 앞면·뒷면 전환
- RavenForge Oval 시안, 클릭해서 지판에 적용하는 바인드룬 v5.0 C1~C4 예시
- 지판 바인딩·퍼플링, 프렛 굵기·닷 재질·목재 노브·버스트·플레이크
- 바디 피스·수종별 넥 라미네이트, EDDA·GRAMR 픽가드 선택 및 견적 반영
- 제조사 자료를 확인한 픽업·브리지·튜너 외형 반영, 코일·킬스위치 별도 추가, 듀얼톤 표시
- 붉은색 등 마감색의 수종별 색조 일관성
- ASKR 멀티스케일 브리지 고정 마감
- 한국어 / 영어 / 독일어 및 좁은 화면
- 기존 가격·옵션 제약·PDF 견적

베이스 3종은 기존 RavenForge 샘플 외곽 위에 목재와 연속된 표면 명암을 합성합니다.
원본 부품의 그림자가 바디에 남지 않도록 재질과 부품을 분리했습니다.
GRAMR는 첨부 도면에서 추출한 벡터 외곽·배치와 별도 참고 텍스처를 사용합니다.
GRAMR 뒷면은 도면 외곽과 볼트온 5볼트 2-2-1 구조도를 표시합니다.
빗금 영역의 볼트는 구조 설명용 기호이며 실제 가공 좌표가 아닙니다. 플레이트는 없습니다.
ASKR·EMBLA 뒷면은 추가 첨부 도면의 외곽·5볼트·후면 커버·배터리 위치를 사용합니다.
EDDA 뒷면은 기존 앞면을 참고한 AI 볼트온 시안이며, 볼트 위치·힐·캐비티는 참고 배치입니다.
Opaque 마감은 원본 이미지를 블러 처리하지 않습니다.
선택한 옵션의 앞면과 뒷면을 전환해 비교할 수 있습니다.
수종별 참고 목재 텍스처를 적용하며 실제 재고 목재의 무늬를 확정하지 않습니다.
확인한 부품은 제품별 SVG 외형으로 표시합니다. 미확인·커스텀 부품은 참고 형상 또는 위치만 표시하며, 헤드머신은 원본 포스트 기준점만 표시합니다.
목재 라미네이트는 피스별 수종 무늬를 적용합니다. 9·13피스 월넛/블러드우드 비교는 견적에 저장되지 않습니다.
핑거램프는 추후 추가 예정으로, 테스트 선택 항목과 미리보기에서 제외했습니다.
전자장치별 노브와 추가 스위치를 별도 표시합니다. 부품 장착 배치는 시각적 예시입니다.
견적의 기존 컨트롤 위치 조건은 유지되므로 실제 제작 배치는 별도 확인이 필요합니다.
맞춤 부품은 미확정 상태를 표시합니다. EDDA와 GRAMR 픽가드는 선택 내용이 사양표와 PDF 견적에 기록됩니다. GRAMR 기본 블랙 아크릴·무광은 기본가에 포함되며 변경 사양은 별도 견적입니다.
EDDA 픽가드는 v17의 원래 외곽으로 복원했습니다. 추가 플레이트는 없으며 노브만 픽가드 밖으로 재배치했습니다. GRAMR는 도면 외곽을 사용합니다.
EMBLA·ASKR에는 확인되지 않은 임의 픽가드를 표시하지 않습니다.
샘플의 새들·튜너 배열은 현행 사양과 다를 수 있습니다.
상세 범위는 docs/CONFIGURATOR_PREVIEW.md에 있습니다.

Source / review: https://github.com/raven-deadwire/RavenForge-Luthier-Intelligence/pull/35
'''

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('output', type=Path)
    args = parser.parse_args()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(args.output, 'w', zipfile.ZIP_DEFLATED) as archive:
        for name in FILES:
            archive.write(ROOT / name, 'source/' + name)
        archive.writestr('RavenForge-Configurator-Test.html', build())
        archive.writestr('START-HERE.txt', README)
    print(args.output)

if __name__ == '__main__':
    main()
