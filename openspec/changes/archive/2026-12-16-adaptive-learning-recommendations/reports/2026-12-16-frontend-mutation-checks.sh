#!/bin/bash
export MSYS_NO_PATHCONV=1
S=/c/Users/anico/AppData/Local/Temp/claude/8216f42c53299745/97ab1739-6860-4add-be93-f4b35a0ab018/scratchpad
run() { bash $S/alr_fe.sh "$1 npx vitest run src/pages/PracticeRecommendations.test.tsx src/pages/PrivacyPage.test.tsx 2>&1 | grep -E 'Tests |FAIL|×' | head -6"; }
mut() { # name file old new
  echo "== MUTATION: $1"
  run "python3 - '$2' '$3' '$4' <<'PY'
import sys
p,o,n=sys.argv[1:4]
s=open(p).read(); assert o in s,(p,o); open(p,'w').write(s.replace(o,n,1))
PY
"
}
echo "== BASELINE"; run ""
mut "link to the practice page removed" src/components/PracticeRecommendationsPanel.tsx 'to={`/subjects/${subjectId}/practice/${item.document_id}`}' 'to={`/subjects/${subjectId}`}'
mut "few notice removed" src/components/PracticeRecommendationsPanel.tsx '{item.few ? <p className="text-sm text-slate-600">{text.few}</p> : null}' ''
mut "rule text removed" src/components/PracticeRecommendationsPanel.tsx '<p className="text-sm text-slate-600">{text.rule[item.kind]}</p>' ''
mut "total of suggestions not shown" src/components/PracticeRecommendationsPanel.tsx 'total > items.length ?' 'false ?'
mut "empty state without saved practice removed" src/components/PracticeRecommendationsPanel.tsx 'if (attempts === 0) return <p role="status">{text.needsPractice}</p>' ''
mut "error state removed" src/components/PracticeRecommendationsPanel.tsx 'if (query.isError) {' 'if (false) {'
mut "switch ignored in the page" src/pages/PracticeHistoryPage.tsx '{adaptiveRecommendationsEnabled() ? (' '{true ? ('
mut "frontend switch no longer needs the progress views" src/lib/features.ts 'learningProgressEnabled() && import.meta.env.VITE_ADAPTIVE' 'import.meta.env.VITE_ADAPTIVE'
