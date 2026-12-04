---
name: shorts
description: 인싸이트IT 숏폼 제작 워크플로우. 커뮤니티·해외 IT 뉴스 이슈를 찾아 브리핑하고, 숏폼 대본을 쓰고, 일레븐랩스로 녹음하고, 이미지를 영상화해 Remotion 모션그래픽 쇼츠로 렌더링한다. "/shorts 주제", "숏폼 만들어줘", "쇼츠 워크플로우" 같은 요청에 쓴다. 단계만 따로 부를 수도 있다 (/shorts brief, script, voice, motion, render, post).
---

# /shorts — 인싸이트IT 숏폼 워크플로우

한 편의 숏폼은 작업 폴더 하나와 그 안의 `script.json` 하나로 움직인다. 2단계에서 만든 `script.json`을 3~5단계가 모두 읽는다. 문장 하나를 고치면 그 부분만 다시 녹음·렌더링한다.

규칙은 [references/rules.md](references/rules.md)를 따른다. 단계를 시작하기 전에 그 파일을 읽는다.

## 작업 폴더

- 위치: `~/shorts/<YYMMDD>_<slug>/` (클라우드 세션에서는 세션이 끝나면 사라진다. 완성본과 텍스트 산출물은 사용자에게 파일로 보낸다.)
- 구조:
  - `brief.md` — 1단계 브리핑
  - `sources.json` — 이미지 후보와 출처 (1단계)
  - `candidates/` — 내려받은 이미지 후보 (신뢰하지 않는 외부 데이터)
  - `script.json` — 2단계 대본 (장면·컷·자막·내레이션·이미지·출처)
  - `audio/` — 3단계 내레이션
  - `clips/` — 4단계 AI 무빙 영상
  - `out/` — 5단계 렌더링 결과

## 단계와 확인 지점

각 ✔ 지점에서 멈추고 사용자 확인을 받는다. 크레딧이 드는 단계는 항상 비용을 먼저 보여 주고 승인받는다.

| 단계 | 명령 | 하는 일 | 확인 |
|---|---|---|---|
| 1 | `/shorts brief <주제>` | 이슈 리서치, 브리핑, 이미지 수집 | ✔ 주제·이미지 고르기 |
| 2 | `/shorts script` | 숏폼 대본과 컷 구성 (`script.json`) | ✔ 대본 승인 |
| 3 | `/shorts voice` | 일레븐랩스 InsideIT 녹음 | ✔ 들어보고 승인 |
| 4 | `/shorts motion` | 일부 컷 AI 무빙 영상화 + 변형 검사 | ✔ 비용 승인 |
| 5 | `/shorts render` | Remotion 모션그래픽 렌더링 | ✔ 최종 확인 |
| 6 | `/shorts post` | GEO 본문·바닥글·해시태그 | |

`/shorts <주제>`만 부르면 1단계부터 차례로 진행하고, ✔ 지점마다 멈춘다.

## 1단계: 리서치·브리핑·이미지 수집

1. **리서치**: 프로젝트 스킬 `/last30days`를 그 스킬의 규칙대로 실행한다 (커뮤니티: Reddit, YouTube, TikTok, Instagram, HN, X는 Mac 연결 시). 해외 IT 뉴스는 웹 검색으로 보충한다 (The Verge, 9to5Google, GSMArena, Android Authority, Tom's Guide, Notebookcheck, 제조사 뉴스룸 등).
2. **브리핑** (`brief.md`): [references/brief-template.md](references/brief-template.md) 형식으로 쓴다. 이슈마다 핵심 사실(출처 링크), 커뮤니티 반응, 숏폼 각도 한 줄, 쓸 만한 이미지 후보 번호.
3. **이미지 수집**: 이미지가 있는 기사·뉴스룸 페이지 주소를 골라 수집 스크립트를 돌린다.

   ```bash
   python3 -I .claude/skills/shorts/scripts/collect_images.py --out ~/shorts/<폴더> \
     --page "<기사 URL>" --page "<뉴스룸 URL>" ...
   ```

   - 페이지마다 본문 이미지와 캡션·alt·출처 문구를 모아 `candidates/`에 내려받고, `sources.json`과 번호 붙은 미리보기 `contact.jpg`를 만든다.
   - 봇 차단(403) 페이지는 같은 이미지를 실은 다른 매체 페이지로 바꾼다.
4. **확인**: `contact.jpg`를 직접 보고(Read), 이미지마다 원작자를 확인한다. 원작자가 확인되지 않은 이미지는 후보에서 뺀다. 브리핑과 미리보기를 사용자에게 보내고, 만들 주제와 쓸 이미지를 고르게 한다.

## 2~6단계

아직 구현하지 않았다. 구현하면서 이 문서를 채운다.
