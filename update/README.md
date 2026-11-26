# update/ — 고친 파일 zip 을 여기에 올리기

Claude 가 준 zip(저장소와 같은 폴더 구조) **하나를 그대로** 이 폴더에 끌어다 놓고 Commit 하면,
GitHub Actions 가 풀어서 제자리에 넣고(지울 파일 = zip 안 `_delete.txt`) zip 은 지운 뒤, 이어서 빌드 → 시험까지 합니다.
결과(완성본)는 Actions 의 그 실행 아래쪽 Artifacts 에서 받기 — **1일 뒤 자동 삭제**.
자세한 순서: `docs/RELEASE_GUIDE.md`. 이 README 는 지우지 마세요(폴더 유지용).
