/* Category filters and translated image labels for About > My Works. */
(() => {
  'use strict';
  const copy = {
    en: {
      image: 'Image', close: 'Close',
      buildMaterials: "Timber for the GRAMR build alongside the specification sheet.",
      buildNeck: "Laminated neck blank on the table saw, with the contrasting center strips visible.",
      buildVise: "Neck blank held between the padded jaws of a bench vise.",
      buildRod: "Truss rod seated in the channel along the center of the neck.",
      buildJig: "Fingerboard blank secured in the fret-slotting jig.",
      buildSlots: "Fingerboard after the fret slots were cut.",
      buildClamps: "Spring clamps hold the fingerboard against the neck blank.",
      photoCount: photos => `${photos} ${photos === 1 ? 'photo' : 'photos'}`,
      filters: 'Filter work by category',
      count: projects => `${projects} ${projects === 1 ? 'project' : 'projects'}`,
      open: title => `Enlarge: ${title}`,
      sabang: "Tall black wooden display stand with four open compartments and a narrow gap beneath the lowest shelf",
      sabangPlants: "Black Sabangtakja between two leafy plants in black and white pots",
      chest: "Open wooden chest with picks and a clip-on tuner above, spare strings and an instrument cable in the drawer below",
      chestDaily: "Glasses and a watch under the lid, a notebook and a charging cable in the drawer",
      chestJoint: "Dovetail drawing showing the three tails as wide as the side panel is thick, with six matching points at the corner",
      chestJointImage: "assets/works/portfolio/dovetail-en.webp",
      practiceStool: "REST 01 stool drawing showing the neck notch and two runners that curve inward to support the instrument body",
      practiceCabinet: "A09 guitar cabinet drawing showing the layout of the two 12-inch speakers",
      practiceTill: "PT 01 hand plane till with an inclined rack, three spare bays in green and two drawers below",
      workshop: 'RavenForge workshop — four-room 3D design study',
      askr: 'ASKR R8 — body and bevel modeling study',
      furniture: 'Furniture coursework — Type 4 and Type 6 assembly, interior and exploded views',
      repair01: 'Two basses hanging on the workshop wall',
      repair02: 'Blue bass with the control cavity open',
      repair03: 'Wiring and controls inside a body cavity',
      repair04: 'Side view of a fingerboard masked between the frets',
      repair05: 'Circuit boards and a battery inside the control cavity',
      repair06: 'Brown bass hanging among the workshop tools',
      repair07: 'A small brush against the fingerboard near the headstock',
      repair08: 'A brush on the fingerboard, seen from the body end',
      repair09: 'A hand tool at a fret on a light-coloured fingerboard',
      repair10: 'Single-cut guitar with green tape around the pickups',
      repair11: 'Two tools meeting at a fret on a dark fingerboard',
      repair12: 'A screwdriver on a bass tuning key',
      repair13: 'Brushing the fingerboard while supporting the neck with a cloth',
      repair14: 'A rotary tool at the edge of the fingerboard',
      repair15: 'A tool against the edge of a strung fingerboard'
    },
    de: {
      image: 'Bild', close: 'Schließen',
      buildMaterials: "Das Holz für den Bau der GRAMR neben dem Datenblatt.",
      buildNeck: "Der verleimte Halsrohling auf der Tischkreissäge. In der Mitte sind die kontrastierenden Holzstreifen zu sehen.",
      buildVise: "Der Halsrohling zwischen den gepolsterten Backen des Schraubstocks.",
      buildRod: "Der Halsstab liegt in der mittig gefrästen Nut des Halsrohlings.",
      buildJig: "Der Griffbrettrohling ist in die Vorrichtung zum Sägen der Bundschlitze eingespannt.",
      buildSlots: "Das Griffbrett nach dem Sägen der Bundschlitze.",
      buildClamps: "Federzwingen pressen das Griffbrett auf den Halsrohling.",
      photoCount: photos => `${photos} ${photos === 1 ? 'Foto' : 'Fotos'}`,
      filters: 'Arbeiten nach Kategorie filtern',
      count: projects => `${projects} ${projects === 1 ? 'Projekt' : 'Projekte'}`,
      open: title => `Vergrößern: ${title}`,
      sabang: "Hohes schwarzes Holzregal mit vier offenen Fächern und einem schmalen Spalt unter dem untersten Boden",
      sabangPlants: "Schwarzes Sabangtakja zwischen zwei Grünpflanzen in einem schwarzen und einem weißen Topf",
      chest: "Offenes Holzkästchen mit Plektren und Clip-Stimmgerät oben sowie Ersatzsaiten und Instrumentenkabel in der Schublade",
      chestDaily: "Brille und Armbanduhr unter dem Deckel, Notizbuch und Ladekabel in der Schublade",
      chestJoint: "Schwalbenschwanzverbindung mit sechs Passpunkten an der Ecke. Die Breite der drei Schwalben entspricht der Dicke der Seitenwand.",
      chestJointImage: "assets/works/portfolio/dovetail-de.webp",
      practiceStool: "Zeichnung des Hockers REST 01 mit Aussparung für den Hals und nach innen gebogenen Kufen als Korpusauflage",
      practiceCabinet: "Zeichnung der Gitarrenbox A09 mit der Anordnung der beiden 12-Zoll-Lautsprecher",
      practiceTill: "Hobelschrank PT 01 mit geneigter Ablage, drei grün markierten Reservefächern und zwei Schubladen",
      workshop: 'RavenForge-Werkstatt — 3D-Entwurf mit vier Räumen',
      askr: 'ASKR R8 — Modellstudie zu Korpus und Abschrägung',
      furniture: 'Möbelübung — Typ 4 und Typ 6, Gesamt-, Innen- und Explosionsansichten',
      repair01: 'Zwei Bässe an der Werkstattwand',
      repair02: 'Blauer Bass mit offenem Elektronikfach',
      repair03: 'Verdrahtung und Regler im Elektronikfach',
      repair04: 'Griffbrett mit Klebeband zwischen den Bünden, von der Seite',
      repair05: 'Platinen und Batterie im Elektronikfach',
      repair06: 'Brauner Bass zwischen Werkzeugen an der Wand',
      repair07: 'Kleine Bürste am Griffbrett nahe der Kopfplatte',
      repair08: 'Bürste auf dem Griffbrett, vom Korpus aus gesehen',
      repair09: 'Handwerkzeug an einem Bund auf hellem Griffbrett',
      repair10: 'Singlecut-Gitarre mit grünem Klebeband an den Tonabnehmern',
      repair11: 'Zwei Werkzeuge an einem Bund auf dunklem Griffbrett',
      repair12: 'Schraubendreher am Stimmflügel eines Basses',
      repair13: 'Bürste auf dem Griffbrett, ein Tuch stützt den Hals',
      repair14: 'Rotationswerkzeug an der Griffbrettkante',
      repair15: 'Werkzeug an der Griffbrettkante bei aufgezogenen Saiten'
    },
    ko: {
      image: '이미지', close: '닫기',
      buildMaterials: "GRAMR 제작용 목재와 사양서.",
      buildNeck: "테이블쏘 위의 적층 넥 블랭크. 중앙에 색이 다른 목재를 겹친 구조가 보인다.",
      buildVise: "작업대 바이스에 보호대를 대고 고정한 넥 블랭크.",
      buildRod: "넥 중앙에 가공한 홈에 끼운 트러스로드.",
      buildJig: "프렛 슬롯 가공 지그에 고정한 지판재.",
      buildSlots: "프렛 슬롯 가공을 마친 지판.",
      buildClamps: "스프링 클램프로 지판과 넥 블랭크를 압착한 모습.",
      photoCount: photos => `사진 ${photos}장`,
      filters: '작업 카테고리',
      count: projects => `프로젝트 ${projects}개`,
      open: title => `${title} 크게 보기`,
      sabang: "검은 기둥 네 개와 사방이 트인 네 칸, 맨 아래 판과 바닥 사이의 틈이 보이는 사방탁자",
      sabangPlants: "검은 화분과 흰 화분 사이에 놓인 사방탁자 위로 잎이 드리운 모습",
      chest: "윗칸에는 피크와 클립 튜너를, 아래 서랍에는 여분의 현과 악기 케이블을 담은 첩채함",
      chestDaily: "윗칸에 안경과 손목시계를, 아래 서랍에 수첩과 충전 케이블을 담은 첩채함",
      chestJoint: "주먹장 세 개의 가로 길이와 옆판 두께가 같고 모서리의 경계 여섯 곳이 이어지는 주먹장 맞춤 상세도",
      chestJointImage: "assets/works/portfolio/dovetail-ko.webp",
      practiceStool: "좌판의 넥 홈과 악기 몸통을 받치도록 안쪽으로 휜 두 썰매발이 보이는 쉼표 스툴 도면",
      practiceCabinet: "12인치 스피커 두 개의 배치를 보여 주는 A09 기타 캐비넷 도면",
      practiceTill: "경사판 여덟 칸 중 예비칸 세 곳을 녹색으로 표시한 PT 01 대패 공구장과 하부 서랍 두 개",
      workshop: 'RavenForge 공방 — 네 개 공간의 3D 설계 모델',
      askr: 'ASKR R8 — 바디와 베벨 모델링 검토',
      furniture: '가구 실습 — TYPE 4·TYPE 6 조립·내부·분해도',
      repair01: '공방 벽에 나란히 걸린 베이스 두 대',
      repair02: '컨트롤 캐비티가 열린 파란색 베이스',
      repair03: '바디 안쪽에 드러난 배선과 컨트롤 부품',
      repair04: '프렛 사이에 초록색 테이프를 붙인 지판의 옆모습',
      repair05: '컨트롤 캐비티 안의 회로 기판과 배터리',
      repair06: '공구 사이에 걸린 갈색 베이스',
      repair07: '헤드 쪽 지판에 작은 솔을 댄 모습',
      repair08: '바디 쪽에서 바라본 지판과 솔질하는 손',
      repair09: '밝은색 지판의 프렛에 손 공구를 댄 모습',
      repair10: '픽업 주변에 초록색 테이프를 붙인 싱글컷 기타',
      repair11: '어두운색 지판의 프렛에 공구 두 개를 댄 모습',
      repair12: '베이스 튜닝 키에 드라이버를 댄 모습',
      repair13: '천으로 넥을 받치고 솔로 지판을 닦는 모습',
      repair14: '지판 가장자리에 회전 공구를 댄 모습',
      repair15: '줄이 걸린 지판 가장자리에 공구를 댄 모습'
    }
  };

  function init() {
    const works = document.getElementById('about-content-works');
    if (!works) return;
    const repairs = works.querySelector('#works-repairs');
    const toolbar = works?.querySelector('.rf-works-toolbar');
    const cards = [...(works?.querySelectorAll('[data-works-categories]') || [])];
    const grid = works?.querySelector('.rf-works-grid');
    const filters = [...(toolbar?.querySelectorAll('[data-works-filter]') || [])];
    const count = works?.querySelector('[data-works-count]');
    const imageButtons = [...works.querySelectorAll('[data-works-image]')];
    const labels = () => copy[document.documentElement.lang.toLowerCase().split('-')[0]] || copy.en;
    const params = new URLSearchParams(location.search);
    const legacyRepairLink = params.get('about') === 'repairs';
    const requested = legacyRepairLink ? 'repairs' : params.get('category');
    const initial = requested || (params.get('about') === 'works' ? 'all' : sessionStorage.getItem('activeWorksCategory'));
    let selected = filters.some(button => button.dataset.worksFilter === initial) ? initial : 'all';

    function updateUrl() {
      const url = new URL(location.href);
      url.searchParams.set('about', 'works');
      if (selected === 'all') url.searchParams.delete('category');
      else url.searchParams.set('category', selected);
      history.replaceState(history.state, '', url);
    }

    function render() {
      const t = labels();
      toolbar?.setAttribute('aria-label', t.filters);
      document.getElementById('image-popup')?.setAttribute('aria-label', t.image);
      document.getElementById('popup-close')?.setAttribute('aria-label', t.close);
      let projects = 0;
      cards.forEach(card => {
        const visible = selected === 'all' || card.dataset.worksCategories.split(' ').includes(selected);
        card.hidden = !visible;
        if (visible) projects += 1;
      });
      if (grid) grid.hidden = projects === 0;
      filters.forEach(button => button.setAttribute('aria-pressed', String(button.dataset.worksFilter === selected)));
      const showRepairs = selected === 'all' || selected === 'repairs';
      if (repairs) repairs.hidden = !showRepairs;
      const photos = showRepairs ? repairs?.querySelectorAll('[data-works-image]').length || 0 : 0;
      if (count) {
        const counts = [];
        if (projects) counts.push(t.count(projects));
        if (photos) counts.push(t.photoCount(photos));
        count.textContent = counts.join(' · ');
      }
      sessionStorage.setItem('activeWorksCategory', selected);

      // Find the open image before a language change replaces the drawing URL.
      const popupImage = document.getElementById('popup-img');
      const matchingButton = imageButtons.find(button => button.dataset.worksImage === popupImage?.getAttribute('src'));
      imageButtons.forEach(button => {
        const title = t[button.dataset.worksLabel];
        if (typeof title !== 'string') return;
        button.setAttribute('aria-label', t.open(title));
        const image = button.querySelector('img');
        if (image) image.alt = title;
        const localizedImage = t[`${button.dataset.worksLabel}Image`];
        if (localizedImage && localizedImage !== button.dataset.worksImage) {
          button.dataset.worksImage = localizedImage;
          if (image) image.src = localizedImage;
          if (popupImage && button === matchingButton) popupImage.src = localizedImage;
        }
        const caption = button.querySelector('[data-works-caption]');
        if (caption) caption.textContent = title;
      });
      if (popupImage && matchingButton) popupImage.alt = t[matchingButton.dataset.worksLabel];
    }

    filters.forEach(button => button.addEventListener('click', () => {
      selected = button.dataset.worksFilter;
      updateUrl();
      render();
    }));
    // The shared popup is capped at 896px; gallery originals are wider, so the
    // frame is widened while one of them is open and restored when it closes.
    const popup = document.getElementById('image-popup');
    const frame = popup?.querySelector('.modal-content');
    let widened = false;
    if (popup && frame) new MutationObserver(() => {
      if (!widened || !popup.classList.contains('hidden')) return;
      widened = false;
      frame.style.maxWidth = '';
    }).observe(popup, { attributes: true, attributeFilter: ['class'] });
    imageButtons.forEach(button => button.addEventListener('click', () => {
      if (typeof window.openImagePopup !== 'function' || !button.dataset.worksImage) return;
      if (frame) { frame.style.maxWidth = 'min(95vw, 1240px)'; widened = true; }
      window.openImagePopup(button.dataset.worksImage, labels()[button.dataset.worksLabel]);
    }));

    window.addEventListener('popstate', () => {
      const params = new URLSearchParams(location.search);
      if (location.hash !== '#about' || !['works', 'repairs'].includes(params.get('about'))) return;
      const requested = params.get('about') === 'repairs' ? 'repairs' : params.get('category');
      selected = filters.some(button => button.dataset.worksFilter === requested) ? requested : 'all';
      render();
    });
    if (legacyRepairLink) updateUrl();

    new MutationObserver(render).observe(document.documentElement, { attributes: true, attributeFilter: ['lang'] });
    render();
    if (toolbar) toolbar.hidden = false;
  }

  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', init, { once: true });
  else init();
})();
