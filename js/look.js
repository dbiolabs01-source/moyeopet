// 모여펫 그림(2026-12-23 새 로고): 목줄과 뼈 이름표, 글자는 외곽선으로 바꾼 것(Pretendard ExtraBold, OFL), 메뉴는 물건 하나씩
const LOOK = {
  // 심볼: a 목줄, b 이름표, g 바탕(둘 사이 틈)
  mark: (a, b, g) => `<path fill="${a}" fill-rule="evenodd" d="M50 4A34 34 0 1 1 50 72 34 34 0 1 1 50 4ZM50 18A20 20 0 1 0 50 58 20 20 0 1 0 50 18Z"/><path fill="${b}" stroke="${g}" stroke-width="4" d="M32 63A9 9 0 0 1 41 71H59A9 9 0 1 1 74 79 9 9 0 1 1 59 88H41A9 9 0 1 1 26 79 9 9 0 0 1 32 63Z"/>`,
  // 진초록 바탕용(기본)과 흰 바탕용(light)
  logo: (cls = "", light) => `<svg class="${cls}" viewBox="12 0 356 104" role="img" aria-label="모여펫">${light ? LOOK.mark("#0F4D3A", "#6E9614", "#fff") : LOOK.mark("#fff", "#D0EE5A", "#0F4D3A")}<path transform="translate(112 86)" fill="${light ? "#13201A" : "#fff"}" d="${LOOK.WORD}"/></svg>`,
  icon: k => `<svg viewBox="0 0 64 64" aria-hidden="true">${LOOK.ICON[k]}</svg>`,
  // 작은 단색 그림: 글자색을 그대로 따른다
  ui: k => `<svg class="ui" viewBox="0 0 24 24" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">${LOOK.UI[k]}</svg>`,
  UI: {
    paw: '<g fill="currentColor" stroke="none"><ellipse cx="5" cy="11.5" rx="2.1" ry="2.7"/><ellipse cx="9.3" cy="6.6" rx="2.2" ry="2.9"/><ellipse cx="14.7" cy="6.6" rx="2.2" ry="2.9"/><ellipse cx="19" cy="11.5" rx="2.1" ry="2.7"/><path d="M12 11.2c-3 0-6 3.400-6 6.200 0 2 1.400 3 3 3 1.200 0 2-.5 3-.5s1.800.5 3 .5c1.600 0 3-1 3-3 0-2.800-3-6.200-6-6.200z"/></g>',
    phone: '<path d="M6.500 3h3l1.500 4.500-2 1.500a12 12 0 0 0 6 6l1.500-2 4.500 1.500v3a2.500 2.500 0 0 1-2.700 2.500A17 17 0 0 1 4 5.700 2.500 2.500 0 0 1 6.500 3z"/>',
    way: '<path d="M21 3 3 10.500l7.500 3L13.500 21z"/>',
    home: '<path d="M3 11.500 12 4l9 7.500M5.500 10v10h13V10M10 20v-5.500h4V20"/>',
    map: '<path d="M12 21s7-6.500 7-11.500a7 7 0 0 0-14 0C5 14.500 12 21 12 21z"/><circle cx="12" cy="9.500" r="2.500"/>',
    chat: '<path d="M4 5h16v11H11l-4.500 4v-4H4z"/>',
    camera: '<path d="M3 8h4l2-3h6l2 3h4v11H3z"/><circle cx="12" cy="13" r="3.500"/>',
    shop: '<path d="M4 10v10h16V10M3 9l2-5h14l2 5a3 3 0 0 1-6 0 3 3 0 0 1-6 0 3 3 0 0 1-6 0zM10 20v-5h4v5"/>',
    find: '<circle cx="11" cy="11" r="6.500"/><path d="m16 16 4.500 4.500"/>',
    plus: '<path d="M12 5v14M5 12h14"/>',
    check: '<path d="m5 12.500 4.500 4.500L19 7.500"/>',
    chart: '<path d="M5 20v-8M12 20V5M19 20v-11"/>',
    app: '<rect x="7" y="3" width="10" height="18" rx="2"/><path d="M12 8v6m-2.500-2.500L12 14l2.500-2.500"/>'
  },
  WORD: "M84.3-12.2L50.1-12.2L50.1-29.5L75.5-29.5L75.5-73.9L10.7-73.9L10.7-29.5L36.2-29.5L36.2-12.2L2.3-12.2L2.3-0.8L84.3-0.8ZM24.6-62.7L61.5-62.7L61.5-40.4L24.6-40.4ZM109.7-74.1C95.9-74.1 86.0-61.7 86.1-42.1C86.0-22.2 95.9-9.8 109.7-9.8C118.3-9.8 125.5-14.8 129.5-23.6L146.9-23.6L146.9 9.6L160.7 9.6L160.7-80.3L146.9-80.3L146.9-62.4L128.5-62.4C124.3-69.9 117.6-74.1 109.7-74.1ZM109.7-61.4C115.8-61.4 119.7-54.9 119.7-42.1C119.7-29.1 115.8-22.6 109.7-22.6C103.7-22.6 99.5-29.1 99.6-42.1C99.5-54.9 103.7-61.4 109.7-61.4ZM132.4-51.1L146.9-51.1L146.9-34.8L132.6-34.8C133.0-37.1 133.1-39.5 133.1-42.1C133.1-45.3 132.9-48.3 132.4-51.1ZM244.9-80.3L231.6-80.3L231.6-18.9L244.9-18.9ZM227.4-78.5L214.5-78.5L214.5-57.1L206.9-57.1L206.9-45.8L214.5-45.8L214.5-27.1L227.4-27.1ZM209.1-73.7L168.0-73.7L168.0-62.5L172.9-62.5L172.9-39.5L166.3-39.4L167.7-28.2C179.3-28.2 197.2-28.4 210.9-31.1L210.3-41.3C208.2-41.1 206.0-40.8 203.7-40.6L203.7-62.5L209.1-62.5ZM220.3-21.6L220.3-23.6L206.4-23.6L206.4-21.6C206.4-13.2 198.4-4.1 178.0-2.0L182.9 8.9C197.8 7.1 207.9 1.6 213.4-6.1C218.9 1.6 229.1 7.1 243.8 8.9L248.8-2.0C228.2-4.1 220.2-13.2 220.3-21.6ZM185.7-39.6L185.7-62.5L191.2-62.5L191.2-39.8Z",
  ICON: {
    hospital: "<path fill='#FFFFFF' d='M25 12a4 4 0 0 1 4-4h6a4 4 0 0 1 4 4v6h-5v-5h-4v5h-5z'/><rect x='8' y='17' width='48' height='38' rx='8' fill='#FFFFFF'/><path fill='#D0EE5A' d='M28 25h8v7h7v8h-7v7h-8v-7h-7v-8h7z'/>",
    grooming: "<g fill='none' stroke-linecap='round'><path stroke='#FFFFFF' stroke-width='7' d='M18 10 39 43M46 10 25 43'/><circle cx='19' cy='48' r='7' stroke='#D0EE5A' stroke-width='6'/><circle cx='45' cy='48' r='7' stroke='#D0EE5A' stroke-width='6'/></g><circle cx='32' cy='32' r='2.500' fill='#0F4D3A'/>",
    boarding: "<path fill='#FFFFFF' d='M6 15a3.500 3.500 0 0 1 7 0v21h45v17a3.500 3.500 0 0 1-7 0v-5H13v5a3.500 3.500 0 0 1-7 0z'/><rect x='16' y='23' width='14' height='10' rx='5' fill='#D0EE5A'/><path fill='#FFFFFF' d='M33 33V27a4 4 0 0 1 4-4h11a10 10 0 0 1 10 10z'/>",
    shop: "<path fill='#D0EE5A' d='M15 31a17 15 0 0 1 34 0z'/><path fill='#FFFFFF' d='M9 31h46a3 3 0 0 1 3 3.500L55.500 49a7 7 0 0 1-7 6h-33a7 7 0 0 1-7-6L6 34.500A3 3 0 0 1 9 31z'/><path fill='#0F4D3A' d='M25 40.500a3.200 3.200 0 0 1 3.200-1.200h7.600a3.200 3.200 0 1 1 2.200 3.700 3.200 3.200 0 1 1-2.200 3.700h-7.600a3.200 3.200 0 1 1-2.200-3.700 3.200 3.200 0 0 1-1-2.500z'/>",
    transport: "<rect x='24' y='7' width='16' height='9' rx='3' fill='#D0EE5A'/><path fill='#FFFFFF' fill-rule='evenodd' d='M21 14h22a7 7 0 0 1 6.600 4.700L53 29a8 8 0 0 1 5 7.500V50a5 5 0 0 1-5 5h-3a5 5 0 0 1-5-5H19a5 5 0 0 1-5 5h-3a5 5 0 0 1-5-5V36.500A8 8 0 0 1 11 29l3.400-10.300A7 7 0 0 1 21 14zM22 20a2 2 0 0 0-1.900 1.400L17.800 28h28.400l-2.300-6.600A2 2 0 0 0 42 20z'/><circle cx='16' cy='39' r='3.500' fill='#D0EE5A'/><circle cx='48' cy='39' r='3.500' fill='#D0EE5A'/>",
    stay: "<path fill='#FFFFFF' d='M28.700 9.300a5 5 0 0 1 6.600 0L56 27.500A4 4 0 0 1 53.300 34H52v15a6 6 0 0 1-6 6H18a6 6 0 0 1-6-6V34h-1.300A4 4 0 0 1 8 27.500z'/><path fill='#D0EE5A' d='M24 55V42a8 8 0 0 1 16 0v13z'/>",
    cremation: "<path fill='#D0EE5A' d='M32 5c6 6.500 8 9.500 8 13.500a8 8 0 0 1-16 0C24 14.500 26 11.500 32 5z'/><path fill='#FFFFFF' d='M26 30h12a5 5 0 0 1 5 5v15H21V35a5 5 0 0 1 5-5z'/><rect x='11' y='49' width='42' height='7' rx='3.500' fill='#FFFFFF'/>",
    insurance: "<path fill='#FFFFFF' d='M29.800 6.800a5 5 0 0 1 4.400 0L51 14a5 5 0 0 1 3 4.600V31c0 13-8 21.500-20 26a6 6 0 0 1-4 0C18 52.500 10 44 10 31V18.600A5 5 0 0 1 13 14z'/><path fill='none' stroke='#D0EE5A' stroke-width='6.500' stroke-linecap='round' stroke-linejoin='round' d='m22 32 7.500 7.500L43 25'/>",
    pharmacy: "<g transform='rotate(45 32 32)'><path fill='#FFFFFF' d='M18 32V20a14 14 0 0 1 28 0v12z'/><path fill='#D0EE5A' d='M18 35h28v9a14 14 0 0 1-28 0z'/></g>",
    cafe: "<path fill='#FFFFFF' fill-rule='evenodd' d='M10 22h38v3h2a10 10 0 0 1 0 20h-3.500A14 14 0 0 1 34 53H24a14 14 0 0 1-14-14zM48 31v8h2a4 4 0 0 0 0-8z'/><path fill='none' stroke='#D0EE5A' stroke-width='5' stroke-linecap='round' d='M22 8v7M34 8v7'/>",
    exhibition: "<path fill='#FFFFFF' d='M12 15h40a5 5 0 0 1 5 5v6a6 6 0 0 0 0 12v6a5 5 0 0 1-5 5H12a5 5 0 0 1-5-5v-6a6 6 0 0 0 0-12v-6a5 5 0 0 1 5-5z'/><path fill='#D0EE5A' d='m32 21 3.300 7.100 7.700.9-5.700 5.300 1.500 7.700-6.800-3.800-6.800 3.800 1.500-7.700L21 29l7.700-.9z'/>",
    tour: "<circle cx='47' cy='17' r='7.500' fill='#D0EE5A'/><path fill='#FFFFFF' d='M21.500 20.500a4 4 0 0 1 7 0L37 35l3-4.500a4 4 0 0 1 6.700 0L57.500 48a4.500 4.500 0 0 1-3.800 7H10.300a4.500 4.500 0 0 1-3.900-6.800z'/>",
    culture: "<path fill='#FFFFFF' d='M29.600 7.600a5 5 0 0 1 4.800 0L55 18.500a3 3 0 0 1-1.500 5.500h-43A3 3 0 0 1 9 18.500z'/><path fill='#D0EE5A' d='M13 28h8v17h-8zM28 28h8v17h-8zM43 28h8v17h-8z'/><rect x='8' y='48' width='48' height='8' rx='3' fill='#FFFFFF'/>",
    community: "<path fill='#D0EE5A' d='M31 25h20a7 7 0 0 1 7 7v12a7 7 0 0 1-7 7v6l-8-6H31a7 7 0 0 1-7-7V32a7 7 0 0 1 7-7z'/><path fill='#FFFFFF' stroke='#0F4D3A' stroke-width='3' d='M13 7h25a8 8 0 0 1 8 8v13a8 8 0 0 1-8 8H23l-9 8v-8h-1a8 8 0 0 1-8-8V15a8 8 0 0 1 8-8z'/>",
    near: "<path fill='#FFFFFF' d='M32 6a21 21 0 0 1 21 21c0 12.500-12 23.500-18 29a4.500 4.500 0 0 1-6 0C23 50.500 11 39.500 11 27A21 21 0 0 1 32 6z'/><circle cx='32' cy='27' r='8.500' fill='#D0EE5A'/>"
  }
};
