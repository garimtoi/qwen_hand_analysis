# Close Issue Command

GitHub 이슈를 해결 완료 후 클로즈하는 워크플로우입니다.

## 사용법
```
/close-issue <issue-number>
```

## 인자
- `$ARGUMENTS`: 클로즈할 이슈 번호 (예: 25, 17)

## 워크플로우

### 1. 이슈 정보 확인
```bash
gh issue view $ARGUMENTS
```

### 2. 해결 내용 요약 작성
이슈를 클로즈하기 전에 다음 정보를 수집:
- 문제 원인 (Root Cause)
- 해결 방법 (Solution)
- 수정된 파일 목록
- 테스트 결과

### 3. 이슈 클로즈 코멘트 작성
```bash
gh issue comment $ARGUMENTS --body "## ✅ 이슈 해결 완료

### 원인 분석
[원인 설명]

### 해결 방법
[해결 방법 설명]

### 수정 파일
- \`path/to/file1\`
- \`path/to/file2\`

### 테스트 결과
- [x] 테스트 항목 1
- [x] 테스트 항목 2

---
🤖 Resolved by Claude Code"
```

### 4. 이슈 클로즈
```bash
gh issue close $ARGUMENTS --reason completed
```

### 5. 관련 커밋 생성 (선택)
수정 사항이 있다면 커밋:
```bash
git add -A
git commit -m "fix: [이슈 제목] (#$ARGUMENTS)"
```

## 예시

```
/close-issue 25
```

위 명령은:
1. 이슈 #25의 상세 정보 확인
2. 해결 코멘트 작성
3. 이슈 클로즈
4. 관련 수정사항 커밋
