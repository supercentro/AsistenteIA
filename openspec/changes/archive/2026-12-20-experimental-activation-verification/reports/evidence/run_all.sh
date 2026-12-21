#!/usr/bin/env bash
# One clean evidence run of stage A: fresh disposable stack, every suite in dependency order, the Playwright
# real-backend suite, and the teardown. Output of each suite goes to results/ and to the console.
set -u
cd "$(dirname "$0")"
WT="C:/Trabajo/Cursos/Liders/New folder/Proyecto_Final_entrega1/Proyecto_Final/AsistenteIA-eav-wt/frontend"
ALL="activity topics signals recommendations preferences questions practice history progress adaptive metering dashboard"
step() { echo; echo "######## $*"; }
step "up";            [ -s current ] && echo "stack already up" || bash stack.sh up | tail -3
step "seed";          python seed.py | tail -2
step "baseline";      bash stack.sh flags | tail -1;                                                python suite_baseline.py | tail -1
step "activity";      bash stack.sh flags activity | tail -1;                                       python suite_phase1.py | tail -1
step "topics";        bash stack.sh flags activity topics | tail -1;                                python suite_phase1b.py | tail -1
step "signals";       bash stack.sh flags activity topics signals | tail -1;                        python suite_phase2.py | tail -1
step "preferences";   bash stack.sh flags activity topics signals preferences | tail -1;            python suite_phase3.py | tail -1
step "practice chain"; bash stack.sh flags activity topics signals preferences questions practice history progress adaptive | tail -1; python suite_phase4.py | tail -1
step "usage";         bash stack.sh flags activity topics signals preferences questions practice history progress adaptive metering dashboard | tail -1; python suite_phase5.py | tail -1
step "all on and rollback"; bash stack.sh flags $ALL | tail -1;                                     python suite_phase6.py | tail -1
step "playwright real-backend"; bash e2e.sh "$WT" real-backend --project=chromium 2>&1 | grep -E "^\s+(ok|x|-) |passed|failed|skipped|did not run" | cut -c1-210
step "curl table (all twelve on)"; bash curl_table.sh > results/curl-table.txt 2>&1; grep -c -- "->" results/curl-table.txt
