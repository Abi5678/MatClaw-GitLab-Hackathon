#!/usr/bin/env bash
##############################################################################
# MatClaw — One-command startup
#
# Usage:
#   ./start.sh          # start everything
#   ./start.sh --stop   # kill all MatClaw processes
##############################################################################

set -e

REPO_DIR="$(cd "$(dirname "$0")" && pwd)"
VENV="$REPO_DIR/.venv/bin"
LOG_DIR="$REPO_DIR/.logs"
mkdir -p "$LOG_DIR"

# ── colours ──────────────────────────────────────────────────────────────────
RED='\033[0;31m'; GREEN='\033[0;32m'; CYAN='\033[0;36m'
YELLOW='\033[1;33m'; BOLD='\033[1m'; NC='\033[0m'

banner() { echo -e "\n${CYAN}${BOLD}$1${NC}"; }
ok()     { echo -e "  ${GREEN}✓${NC} $1"; }
warn()   { echo -e "  ${YELLOW}⚠${NC}  $1"; }
err()    { echo -e "  ${RED}✗${NC} $1"; }

# ── stop mode ────────────────────────────────────────────────────────────────
if [[ "$1" == "--stop" ]]; then
  banner "Stopping MatClaw services..."
  pkill -f "uvicorn src.matclaw.api.server" 2>/dev/null && ok "FastAPI stopped" || warn "FastAPI not running"
  pkill -f "vite"                           2>/dev/null && ok "Vite stopped"    || warn "Vite not running"
  pkill -f "streamlit run"                  2>/dev/null && ok "Streamlit stopped" || warn "Streamlit not running"
  exit 0
fi

# ── header ───────────────────────────────────────────────────────────────────
echo -e "${BOLD}"
echo "  ███╗   ███╗ █████╗ ████████╗ ██████╗██╗      █████╗ ██╗    ██╗"
echo "  ████╗ ████║██╔══██╗╚══██╔══╝██╔════╝██║     ██╔══██╗██║    ██║"
echo "  ██╔████╔██║███████║   ██║   ██║     ██║     ███████║██║ █╗ ██║"
echo "  ██║╚██╔╝██║██╔══██║   ██║   ██║     ██║     ██╔══██║██║███╗██║"
echo "  ██║ ╚═╝ ██║██║  ██║   ██║   ╚██████╗███████╗██║  ██║╚███╔███╔╝"
echo "  ╚═╝     ╚═╝╚═╝  ╚═╝   ╚═╝    ╚═════╝╚══════╝╚═╝  ╚═╝ ╚══╝╚══╝"
echo -e "${NC}"
echo -e "  ${CYAN}Autonomous MATLAB Engineering Agent${NC}  v2.0"
echo -e "  GitLab AI Hackathon — matclaw1/matclaw\n"

# ── load .env ─────────────────────────────────────────────────────────────────
if [[ -f "$REPO_DIR/.env" ]]; then
  export $(grep -v '^#' "$REPO_DIR/.env" | xargs) 2>/dev/null
  ok "Loaded .env"
else
  warn ".env not found — using environment variables only"
fi

# ── check MATLAB session ──────────────────────────────────────────────────────
banner "Checking MATLAB..."
SESSION="${MATLAB_SESSION:-MatClawShared}"
MATLAB_OK=$("$VENV/python3" -c "
import matlab.engine
sessions = matlab.engine.find_matlab()
print('ok' if '$SESSION' in sessions else 'missing')
" 2>/dev/null)

if [[ "$MATLAB_OK" == "ok" ]]; then
  ok "MATLAB session '$SESSION' found"
else
  warn "MATLAB session '$SESSION' not found"
  echo -e "     ${YELLOW}→ In MATLAB Command Window run:${NC} matlab.engine.shareEngine"
  echo    "     Continuing anyway — skills will run without MATLAB where possible"
fi

# ── start FastAPI bridge ──────────────────────────────────────────────────────
banner "Starting FastAPI bridge  (port 8000)..."
lsof -ti:8000 | xargs kill -9 2>/dev/null || true
MATLAB_SESSION="$SESSION" MATCLAW_MATLAB__ENABLED=true \
  "$VENV/uvicorn" src.matclaw.api.server:app \
  --host 0.0.0.0 --port 8000 --reload \
  > "$LOG_DIR/api.log" 2>&1 &
API_PID=$!
sleep 2

if kill -0 "$API_PID" 2>/dev/null; then
  ok "FastAPI running  →  http://localhost:8000/api/status  (PID $API_PID)"
else
  err "FastAPI failed to start — check $LOG_DIR/api.log"
fi

# ── start React dev server ────────────────────────────────────────────────────
banner "Starting React dashboard  (port 5173)..."
lsof -ti:5173 | xargs kill -9 2>/dev/null || true
cd "$REPO_DIR/web" && npm run dev > "$LOG_DIR/web.log" 2>&1 &
WEB_PID=$!
cd "$REPO_DIR"
sleep 3

if kill -0 "$WEB_PID" 2>/dev/null; then
  ok "React UI running  →  http://localhost:5173  (PID $WEB_PID)"
else
  err "React UI failed — check $LOG_DIR/web.log"
fi

# ── done ─────────────────────────────────────────────────────────────────────
echo ""
echo -e "  ${BOLD}${GREEN}MatClaw is ready!${NC}"
echo ""
echo -e "  ${CYAN}▸ Dashboard${NC}   http://localhost:5173/app/control"
echo -e "  ${CYAN}▸ API docs${NC}    http://localhost:8000/docs"
echo -e "  ${CYAN}▸ API status${NC}  http://localhost:8000/api/status"
echo ""
echo -e "  ${YELLOW}Logs:${NC} $LOG_DIR/"
echo -e "  ${YELLOW}Stop:${NC} ./start.sh --stop"
echo ""
echo -e "  ${BOLD}Try in the Conversational Lab:${NC}"
echo "    analyze signal wave_test"
echo "    review matlab/matclaw_demo.m"
echo "    audit workspace"
echo "    run pid optimizer"
echo ""
