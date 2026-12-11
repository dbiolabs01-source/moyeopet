// 화면 설정. 서비스 이름이 정해지면 여기 한 곳만 바꾼다.
// 카카오 JavaScript 키는 브라우저에 드러나는 것이 정상이며, 콘솔에 등록한 도메인에서만 작동한다.
// 수파베이스 주소와 공개 키(publishable)도 브라우저용이라 드러나도 된다. 권한은 서버의 행 단위 규칙이 지킨다. 비밀 키는 넣지 않는다.
window.APP = {
  name: "모여펫",
  kakaoJsKey: "922658b95cb78da434badf6fbd2cf28c",
  supabaseUrl: "https://czdxyyioooufylqvnbnx.supabase.co",
  supabaseKey: "sb_publishable_jbxzM0LucvQELpNmlmJFqg_tsdkvmSg",
  start: { lat: 37.4979, lng: 127.0276 }   // 처음 여는 위치: 강남역
};
