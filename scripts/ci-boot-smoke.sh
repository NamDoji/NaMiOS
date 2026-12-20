#!/usr/bin/env bash
# ci-boot-smoke.sh — Pha 1 cua docs/roadmap/LEVEL-UP/02-QEMU-CI-BOOTTEST.md.
#
# Boot-test ISO NaMiOS HEADLESS trong QEMU (UEFI/OVMF, KVM-else-TCG, CHI -cdrom
# read-only theo INSTALL-001) + QMP screendump + VONG CHO "desktop-ready" + ASSERT
# PASS/FAIL that su. Thay cho kieu "bom phim mu + chup base64 cho NGUOI xem" cua
# iso-shoot.yml — do la cho sinh ra false-green 06/11 (ISO ket o boot menu nhung
# CI van XANH vi khong co bat ky assert nao).
#
# QUAN HE voi scripts/boot-test-qemu.sh (KHONG sua file do):
#   boot-test-qemu.sh la launcher QEMU chuan da duoc review (UEFI/OVMF, KVM-else-TCG,
#   chi -cdrom, OVMF_VARS copy tmp + trap). O che do --headless no CO Y dung
#   `-monitor none -serial stdio` => KHONG expose QMP socket, KHONG xuat serial ra
#   FILE, KHONG co serial thu 2 cho beacon. Pha 1 can CA BA thu do de assert bang
#   may (QMP screendump + serial file). Vi vay ci-boot-smoke.sh TU phat lenh QEMU,
#   nhung GIU NGUYEN cac bat bien an toan cua boot-test-qemu.sh (list OVMF, phat
#   hien KVM, chi -cdrom/khong gan dia cung, OVMF_VARS ghi vao ban copy tmp + trap
#   xoa). boot-test-qemu.sh van la launcher doc lap chinh thuc, khong bi dong cham.
#
# TRUNG THUC VE GIOI HAN (CLAUDE.md + muc 6 cua tai lieu):
#   - KVM tang toc CPU, KHONG tang toc GPU. Desktop trong CI render software-raster
#     (hook 0400 ep LIBGL_ALWAYS_SOFTWARE / tat Wayland). => Anh "dep" o day chi la
#     CHI BAO, KHONG thay the danh gia tren GPU/phan cung that.
#   - Pha 1 CHI dung "Tang C" (screendump + phan tich anh). Day la CONG LONG: no
#     chac chan GIET 2 lop false-green cu the (man den suot, va man KHONG BAO GIO
#     doi = ket boot menu nhu 06/11), nhung KHONG phai bang chung desktop da ve xong.
#     Bang chung chac chan hon den tu serial marker `Reached target graphical`
#     (Pha 2) va beacon co cau truc (Pha 3) — chua bat trong Pha 1 vi khong doi ISO.
#     Neu serial.log TINH CO co marker graphical (vd host them console=ttyS0) thi
#     script dung no lam tin hieu MANH. Mac dinh Pha 1 serial thuong rong => chi
#     con Tang C.
#   - Wine/.NET (M2/M4), Calamares cai len dia that, Secure Boot key that, thiet bi
#     that (Wi-Fi/BT/in/suspend) VAN can IT build-host / USB that. QEMU khong dai dien.
#
# AN TOAN (CLAUDE.md): set -euo pipefail; moi tham so qua argv; KHONG eval/curl|bash;
#   chi -cdrom read-only (khong gan virtual hard disk — INSTALL-001); OVMF_VARS ghi
#   vao ban copy trong mktemp -d, xoa bang trap EXIT; QEMU bi kill + clamp hard-timeout.
#
# Cach dung:
#   scripts/ci-boot-smoke.sh --iso PATH.iso [tuy chon]
#   scripts/ci-boot-smoke.sh --parts-dir DIR_CHUA_*.iso.*.part [tuy chon]
#   scripts/ci-boot-smoke.sh --release-tag iso-YYYYMMDD [tuy chon]   # can gh + GH_TOKEN
#
# Tuy chon:
#   --iso PATH            Duong dan file .iso truc tiep.
#   --parts-dir DIR       Thu muc chua cac phan *.iso.*.part (ghep lai nhu ghep-iso.sh).
#   --release-tag TAG     Tai cac .part tu GitHub Release tag nay (gh) roi ghep.
#   --mode uefi|bios      Firmware (mac dinh uefi — INSTALL-002; bios chi de doi chieu).
#   --memory MB           RAM (mac dinh 4096).
#   --cpus N              vCPU (mac dinh 2).
#   --no-kvm              Ep TCG (cham) ngay ca khi co /dev/kvm.
#   --ready-timeout S     Het S giay ma chua desktop-ready => FAIL (mac dinh: kvm 480, tcg 1500).
#   --hard-timeout S      Gioi han cung giet QEMU du the nao (mac dinh: kvm 1800, tcg 3300).
#   --poll-interval S     Chu ky chup/kiem (mac dinh 15).
#   --out-dir DIR         Noi ghi serial.log/beacon.log/shots/*.png/smoke-result.json
#                         (mac dinh boot-evidence).
#   --ovmf-code PATH / --ovmf-vars-template PATH   Ep vi tri OVMF neu khac mac dinh.
#   -h | --help
#
# Exit code (dong bo muc 5 cua tai lieu):
#   0  PASS  — desktop-ready (Tang C qua, hoac serial marker graphical).
#   1  loi cau hinh / khong tim/khong ghep duoc ISO.
#   2  loi tham so argv.
#   3  BLOCKED — thieu qemu-system-x86_64 / OVMF / ImageMagick / python3.
#   4  FAIL  — boot KHONG toi desktop: man den suot, ket boot menu (khong doi),
#             qemu loi/thoat som, hoac het ready-timeout.
#   5  FAIL  — dich vu/autologin fail (danh cho Pha 3 beacon; chua dung o Pha 1).

set -euo pipefail

# ---- mac dinh ---------------------------------------------------------------
ISO_PATH=""
PARTS_DIR=""
RELEASE_TAG=""
MODE="uefi"
MEMORY_MB="4096"
CPUS="2"
USE_KVM=1
READY_TIMEOUT=""      # tu chon theo accel neu rong
HARD_TIMEOUT=""       # tu chon theo accel neu rong
POLL_INTERVAL="15"
OUT_DIR="boot-evidence"
OVMF_CODE_OVERRIDE=""
OVMF_VARS_TEMPLATE_OVERRIDE=""

# nguong phan tich anh (Tang C) — deu co the chinh qua env khi can.
BLACK_MEAN_MAX="${BLACK_MEAN_MAX:-0.015}"   # gray mean [0..1] <= nguong => coi la "man den"
CHANGE_MIN="${CHANGE_MIN:-0.15}"            # phan pixel doi so voi baseline (boot menu) >= => "da doi"
ENTER_MAX="${ENTER_MAX:-3}"                  # so lan toi da bam Enter qua menu boot (KHONG bom mu)
SETTLE_MAX="${SETTLE_MAX:-0.05}"            # diff khung-lien-khung < => man da "lang" (khong con chuyen canh)
CONSEC_NEEDED="${CONSEC_NEEDED:-2}"         # so lan lien tiep thoa (non-black & moved & settled)

log()  { printf '[ci-boot-smoke] %s\n' "$*"; }
err()  { printf '[ci-boot-smoke] LOI: %s\n' "$*" >&2; }

# ---- parse argv (an toan) ---------------------------------------------------
while [ $# -gt 0 ]; do
  case "$1" in
    --iso)          [ $# -ge 2 ] || { err "--iso can PATH"; exit 2; }; ISO_PATH="$2"; shift 2 ;;
    --parts-dir)    [ $# -ge 2 ] || { err "--parts-dir can DIR"; exit 2; }; PARTS_DIR="$2"; shift 2 ;;
    --release-tag)  [ $# -ge 2 ] || { err "--release-tag can TAG"; exit 2; }; RELEASE_TAG="$2"; shift 2 ;;
    --mode)         [ $# -ge 2 ] || { err "--mode can uefi|bios"; exit 2; }; MODE="$2"; shift 2 ;;
    --memory)       [ $# -ge 2 ] || { err "--memory can so MB"; exit 2; }; MEMORY_MB="$2"; shift 2 ;;
    --cpus)         [ $# -ge 2 ] || { err "--cpus can so"; exit 2; }; CPUS="$2"; shift 2 ;;
    --no-kvm)       USE_KVM=0; shift ;;
    --ready-timeout)[ $# -ge 2 ] || { err "--ready-timeout can so giay"; exit 2; }; READY_TIMEOUT="$2"; shift 2 ;;
    --hard-timeout) [ $# -ge 2 ] || { err "--hard-timeout can so giay"; exit 2; }; HARD_TIMEOUT="$2"; shift 2 ;;
    --poll-interval)[ $# -ge 2 ] || { err "--poll-interval can so giay"; exit 2; }; POLL_INTERVAL="$2"; shift 2 ;;
    --out-dir)      [ $# -ge 2 ] || { err "--out-dir can DIR"; exit 2; }; OUT_DIR="$2"; shift 2 ;;
    --ovmf-code)    [ $# -ge 2 ] || { err "--ovmf-code can PATH"; exit 2; }; OVMF_CODE_OVERRIDE="$2"; shift 2 ;;
    --ovmf-vars-template) [ $# -ge 2 ] || { err "--ovmf-vars-template can PATH"; exit 2; }; OVMF_VARS_TEMPLATE_OVERRIDE="$2"; shift 2 ;;
    -h|--help)
      sed -n '1,70p' "$0" | sed 's/^# \{0,1\}//'; exit 0 ;;
    --) shift; break ;;
    -*) err "tham so khong ro: $1"; exit 2 ;;
    *)  err "tham so thua: $1"; exit 2 ;;
  esac
done

case "${MODE}" in uefi|bios) ;; *) err "--mode phai uefi|bios"; exit 2 ;; esac
case "${MEMORY_MB}" in ''|*[!0-9]*) err "--memory phai la so"; exit 2 ;; esac
case "${CPUS}" in ''|*[!0-9]*) err "--cpus phai la so"; exit 2 ;; esac
case "${POLL_INTERVAL}" in ''|*[!0-9]*) err "--poll-interval phai la so"; exit 2 ;; esac
[ -z "${READY_TIMEOUT}" ] || case "${READY_TIMEOUT}" in ''|*[!0-9]*) err "--ready-timeout phai la so"; exit 2 ;; esac
[ -z "${HARD_TIMEOUT}" ]  || case "${HARD_TIMEOUT}"  in ''|*[!0-9]*) err "--hard-timeout phai la so";  exit 2 ;; esac

mkdir -p "${OUT_DIR}/shots"
SERIAL="${OUT_DIR}/serial.log"
BEACON="${OUT_DIR}/beacon.log"
RESULT_JSON="${OUT_DIR}/smoke-result.json"
: > "${SERIAL}"; : > "${BEACON}"

# ---- bien trang thai ket qua ------------------------------------------------
ACCEL=""; QPID=""; TMP_DIR=""; QMP_SOCK=""; QMP_PY=""
BASELINE=""; BASELINE_MEAN="0"; FINAL_MEAN="0"; MAX_CHANGE="0"
SERIAL_GRAPHICAL=0; FRAMES=0; READY_SECONDS="-1"; START_TS=""

json_escape() { printf '%s' "$1" | sed 's/\\/\\\\/g; s/"/\\"/g'; }

write_result() {
  # $1=result (PASS|FAIL|BLOCKED)  $2=reason  $3=exit-code (de ghi lai)
  local r re ec
  r="$(json_escape "$1")"; re="$(json_escape "$2")"; ec="$3"
  cat > "${RESULT_JSON}" <<EOF
{
  "result": "${r}",
  "reason": "${re}",
  "exit_code": ${ec},
  "accel": "$(json_escape "${ACCEL:-unknown}")",
  "iso": "$(json_escape "${ISO_PATH}")",
  "frames_captured": ${FRAMES},
  "baseline_mean": ${BASELINE_MEAN:-0},
  "final_mean": ${FINAL_MEAN:-0},
  "max_change_fraction": ${MAX_CHANGE:-0},
  "serial_graphical_marker": $([ "${SERIAL_GRAPHICAL}" -eq 1 ] && echo true || echo false),
  "ready_seconds": ${READY_SECONDS},
  "black_mean_max": ${BLACK_MEAN_MAX},
  "change_min_fraction": ${CHANGE_MIN},
  "generated_at": "$(date -u +%Y-%m-%dT%H:%M:%SZ)"
}
EOF
}

finish() { # $1=result $2=reason $3=exit
  write_result "$1" "$2" "$3"
  if [ "$1" = "PASS" ]; then log "KET QUA: PASS — $2"; else err "KET QUA: $1 — $2"; fi
  log "Bang chung: ${RESULT_JSON} , ${SERIAL} , ${BEACON} , ${OUT_DIR}/shots/"
  exit "$3"
}

# ---- 0) ghep/ xac dinh ISO --------------------------------------------------
reassemble_dir() { # $1=dir -> set ISO_PATH, kiem sha256 neu co
  local dir="$1" first base
  first="$(ls -- "${dir}"/*.iso.*.part 2>/dev/null | head -n1 || true)"
  [ -n "${first}" ] || { err "khong thay *.iso.*.part trong ${dir}"; exit 1; }
  base="$(printf '%s' "${first}" | sed 's/\.[0-9][0-9]*\.part$//')"   # vd .../namios-...amd64.iso
  log "ghep cac phan -> ${base}"
  # shellcheck disable=SC2086
  cat -- "${base}".*.part > "${base}"
  if [ -f "${base}.sha256" ]; then
    log "kiem sha256 theo ${base}.sha256"
    ( cd -- "${dir}" && sha256sum -c "$(basename -- "${base}").sha256" ) \
      || finish "FAIL" "sha256 cua ISO ghep lai KHONG khop — ISO hong" 1
  else
    log "CANH BAO: khong co ${base}.sha256 — bo qua kiem sha256"
  fi
  ISO_PATH="${base}"
}

if [ -n "${RELEASE_TAG}" ]; then
  command -v gh >/dev/null 2>&1 || { err "--release-tag can 'gh' (GitHub CLI) + GH_TOKEN"; exit 1; }
  DL="${OUT_DIR}/iso-dl"; mkdir -p "${DL}"
  log "tai release ${RELEASE_TAG} (.part + .sha256) ve ${DL}"
  gh release download "${RELEASE_TAG}" -D "${DL}" --pattern '*.part' --pattern '*.sha256' --clobber \
    || finish "FAIL" "gh release download ${RELEASE_TAG} that bai" 1
  reassemble_dir "${DL}"
elif [ -n "${PARTS_DIR}" ]; then
  [ -d "${PARTS_DIR}" ] || { err "--parts-dir khong ton tai: ${PARTS_DIR}"; exit 1; }
  reassemble_dir "${PARTS_DIR}"
elif [ -n "${ISO_PATH}" ]; then
  : # dung truc tiep
else
  err "can mot trong: --iso PATH | --parts-dir DIR | --release-tag TAG"; exit 2
fi

[ -f "${ISO_PATH}" ] || { err "khong tim thay ISO: ${ISO_PATH}"; exit 1; }
ISO_PATH="$(cd -- "$(dirname -- "${ISO_PATH}")" >/dev/null 2>&1 && pwd -P)/$(basename -- "${ISO_PATH}")"
log "ISO: ${ISO_PATH} ($(du -h "${ISO_PATH}" 2>/dev/null | cut -f1 || echo '?'))"

# ---- 1) preflight cong cu (BLOCKED neu thieu) -------------------------------
MISSING=""
command -v qemu-system-x86_64 >/dev/null 2>&1 || MISSING="${MISSING} qemu-system-x86(qemu-system-x86_64)"
command -v convert  >/dev/null 2>&1 || MISSING="${MISSING} imagemagick(convert)"
command -v compare  >/dev/null 2>&1 || MISSING="${MISSING} imagemagick(compare)"
command -v identify >/dev/null 2>&1 || MISSING="${MISSING} imagemagick(identify)"
command -v python3  >/dev/null 2>&1 || MISSING="${MISSING} python3"
if [ -n "${MISSING}" ]; then
  finish "BLOCKED" "thieu cong cu:${MISSING}. Cai: sudo apt-get install -y qemu-system-x86 qemu-utils ovmf imagemagick python3" 3
fi

# accel + CPU: KVM neu /dev/kvm doc-ghi duoc, else TCG. accel=kvm:tcg de QEMU TU
# tut TCG neu KVM bien mat luc chay (job khong gay, chi cham). LUU Y: -cpu host chi
# hop le duoi KVM; neu KVM that su tut ve TCG o runtime thi -cpu host se bao loi va
# QEMU thoat != 0 => ta bao FAIL(qemu error) RO RANG (khong phai false-green).
if [ "${USE_KVM}" -eq 1 ] && [ -e /dev/kvm ] && [ -r /dev/kvm ] && [ -w /dev/kvm ]; then
  ACCEL="kvm:tcg"; CPU_ARGS=(-cpu host)
  log "accel=kvm:tcg (/dev/kvm doc-ghi duoc) — boot nhanh"
else
  ACCEL="tcg";     CPU_ARGS=(-cpu max)
  [ "${USE_KVM}" -eq 1 ] && log "accel=tcg (khong co /dev/kvm doc-ghi) — CHAM, chi kiem cau truc boot" \
                         || log "accel=tcg (ep --no-kvm) — CHAM"
fi

# timeout mac dinh theo accel neu nguoi dung khong dat
if [ -z "${READY_TIMEOUT}" ]; then [ "${ACCEL%%:*}" = "kvm" ] && READY_TIMEOUT=480 || READY_TIMEOUT=1500; fi
if [ -z "${HARD_TIMEOUT}"  ]; then [ "${ACCEL%%:*}" = "kvm" ] && HARD_TIMEOUT=1800 || HARD_TIMEOUT=3300; fi
log "ready-timeout=${READY_TIMEOUT}s hard-timeout=${HARD_TIMEOUT}s poll=${POLL_INTERVAL}s"

# ---- OVMF (UEFI) ------------------------------------------------------------
OVMF_ARGS=()
TMP_DIR="$(mktemp -d "${TMPDIR:-/tmp}/namios-ci-boot.XXXXXX")"
QMP_SOCK="${TMP_DIR}/qmp.sock"
QMP_PY="${TMP_DIR}/qmp.py"

cleanup() {
  if [ -n "${QPID}" ] && kill -0 "${QPID}" 2>/dev/null; then
    [ -S "${QMP_SOCK}" ] && python3 "${QMP_PY}" "${QMP_SOCK}" quit >/dev/null 2>&1 || true
    sleep 2; kill "${QPID}" 2>/dev/null || true
    sleep 1; kill -9 "${QPID}" 2>/dev/null || true
  fi
  [ -n "${TMP_DIR}" ] && [ -d "${TMP_DIR}" ] && rm -rf -- "${TMP_DIR}" || true
}
trap cleanup EXIT INT TERM

if [ "${MODE}" = "uefi" ]; then
  OVMF_CODE=""
  if [ -n "${OVMF_CODE_OVERRIDE}" ]; then OVMF_CODE="${OVMF_CODE_OVERRIDE}"; else
    for p in /usr/share/OVMF/OVMF_CODE_4M.fd /usr/share/OVMF/OVMF_CODE.fd \
             /usr/share/OVMF/OVMF.fd /usr/share/ovmf/OVMF.fd /usr/share/qemu/OVMF.fd; do
      [ -r "${p}" ] && { OVMF_CODE="${p}"; break; }
    done
  fi
  [ -n "${OVMF_CODE}" ] && [ -r "${OVMF_CODE}" ] || finish "BLOCKED" "khong thay OVMF_CODE (UEFI). Cai: sudo apt-get install -y ovmf" 3

  OVMF_VARS_TEMPLATE=""
  if [ -n "${OVMF_VARS_TEMPLATE_OVERRIDE}" ]; then OVMF_VARS_TEMPLATE="${OVMF_VARS_TEMPLATE_OVERRIDE}"; else
    for p in /usr/share/OVMF/OVMF_VARS_4M.fd /usr/share/OVMF/OVMF_VARS.fd /usr/share/ovmf/OVMF_VARS.fd; do
      [ -r "${p}" ] && { OVMF_VARS_TEMPLATE="${p}"; break; }
    done
  fi
  [ -n "${OVMF_VARS_TEMPLATE}" ] && [ -r "${OVMF_VARS_TEMPLATE}" ] || finish "BLOCKED" "khong thay OVMF_VARS template (UEFI NVRAM). Cai: sudo apt-get install -y ovmf" 3

  OVMF_VARS_RW="${TMP_DIR}/OVMF_VARS.fd"
  cp -- "${OVMF_VARS_TEMPLATE}" "${OVMF_VARS_RW}"
  OVMF_ARGS=(
    -drive "if=pflash,format=raw,readonly=on,file=${OVMF_CODE}"
    -drive "if=pflash,format=raw,file=${OVMF_VARS_RW}"
  )
  log "OVMF_CODE=${OVMF_CODE}  OVMF_VARS(copy tmp)=${OVMF_VARS_RW}"
fi

# ---- helper QMP (python3, one-shot; handshake qmp_capabilities) -------------
cat > "${QMP_PY}" <<'PY'
import json, socket, sys, time
sock_path = sys.argv[1]
cmd = sys.argv[2]
arg = sys.argv[3] if len(sys.argv) > 3 else None
try:
    s = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
    s.settimeout(15)
    s.connect(sock_path)
    f = s.makefile('rw', buffering=1, encoding='utf-8', newline='\n')
    f.readline()                                   # QMP greeting
    f.write(json.dumps({"execute": "qmp_capabilities"}) + "\n"); f.flush()
    f.readline()                                   # ack
    if cmd == "screendump":
        req = {"execute": "screendump", "arguments": {"filename": arg}}
    elif cmd == "sendkey":
        # Gui MOT phim (mac dinh Enter 'ret') de chon muc mac dinh o menu boot.
        req = {"execute": "send-key",
               "arguments": {"keys": [{"type": "qcode", "data": arg or "ret"}]}}
    else:
        req = {"execute": cmd}
    f.write(json.dumps(req) + "\n"); f.flush()
    deadline = time.time() + 15
    while time.time() < deadline:
        line = f.readline()
        if not line:
            break
        try:
            obj = json.loads(line)
        except ValueError:
            continue
        if "return" in obj:
            print(json.dumps(obj.get("return"))); sys.exit(0)
        if "error" in obj:
            sys.stderr.write(json.dumps(obj["error"]) + "\n"); sys.exit(3)
    sys.exit(2)
except Exception as e:                             # noqa: BLE001
    sys.stderr.write("qmp-err: %s\n" % e); sys.exit(4)
PY

# ---- phan tich anh (Tang C) -------------------------------------------------
gray_mean() { convert "$1" -colorspace Gray -format '%[fx:mean]' info: 2>/dev/null || echo 0; }

is_nonblack() { awk -v m="$1" -v th="${BLACK_MEAN_MAX}" 'BEGIN{exit !((m+0) > (th+0))}'; }
frac_ge()     { awk -v a="$1" -v b="$2" 'BEGIN{exit !((a+0) >= (b+0))}'; }
frac_lt()     { awk -v a="$1" -v b="$2" 'BEGIN{exit !((a+0) <  (b+0))}'; }

change_frac() { # $1=anh goc $2=anh moi -> phan pixel khac nhau [0..1]
  local a="$1" b="$2" tot ae num
  tot="$(identify -format '%[fx:w*h]' "$a" 2>/dev/null || echo 0)"
  case "${tot}" in ''|*[!0-9]*) echo 0; return ;; esac
  [ "${tot}" -gt 0 ] || { echo 0; return; }
  ae="$(compare -metric AE -fuzz 10% "$a" "$b" null: 2>&1 || true)"
  num="$(printf '%s' "${ae}" | grep -oE '[0-9]+' | head -1 || true)"
  [ -n "${num}" ] || num=0
  awk -v n="${num}" -v t="${tot}" 'BEGIN{ printf "%.6f", (t>0)? n/t : 0 }'
}

screendump_png() { # $1=png dich -> 0 neu chup duoc
  local png="$1" ppm="${TMP_DIR}/s.ppm"
  rm -f "${ppm}"
  if python3 "${QMP_PY}" "${QMP_SOCK}" screendump "${ppm}" >/dev/null 2>&1 && [ -s "${ppm}" ]; then
    convert "${ppm}" "${png}" 2>/dev/null || cp -- "${ppm}" "${png%.png}.ppm"
    rm -f "${ppm}"
    [ -s "${png}" ]
    return $?
  fi
  return 1
}

# ---- lenh QEMU: CHI -cdrom read-only (INSTALL-001), QMP + 2 serial ----------
QEMU_ARGS=(
  -name "namios-ci-boottest"
  -machine "q35,accel=${ACCEL}"
  "${CPU_ARGS[@]}"
  -m "${MEMORY_MB}" -smp "${CPUS}"
  "${OVMF_ARGS[@]}"
  -cdrom "${ISO_PATH}" -boot d
  -vga std -display none
  -serial "file:${SERIAL}"
  -serial "file:${BEACON}"
  -qmp "unix:${QMP_SOCK},server=on,wait=off"
  -rtc base=utc -no-reboot -net none
)
log "qemu-system-x86_64 ${QEMU_ARGS[*]}"
log "KHONG gan virtual hard disk (chi -cdrom read-only) => dung INSTALL-001."

# clamp cung bang `timeout` — ke ca neu vong cho treo, QEMU van bi giet.
if command -v timeout >/dev/null 2>&1; then
  timeout --signal=TERM --kill-after=15s "${HARD_TIMEOUT}s" qemu-system-x86_64 "${QEMU_ARGS[@]}" >/dev/null 2>>"${OUT_DIR}/qemu.stderr.log" &
else
  qemu-system-x86_64 "${QEMU_ARGS[@]}" >/dev/null 2>>"${OUT_DIR}/qemu.stderr.log" &
fi
QPID=$!
log "QEMU pid=${QPID}"

# cho QMP socket san sang (toi 30s)
for _ in $(seq 1 30); do [ -S "${QMP_SOCK}" ] && break; sleep 1; done
[ -S "${QMP_SOCK}" ] || { kill -0 "${QPID}" 2>/dev/null || true; finish "FAIL" "QEMU khong mo duoc QMP socket (co the loi khoi dong — xem qemu.stderr.log)" 4; }

# ---- 4) VONG CHO desktop-ready ---------------------------------------------
START_TS="$(date +%s)"
PREV_FRAME=""
CONSEC=0
ENTER_SENT=0

while :; do
  NOW="$(date +%s)"; ELAPSED=$((NOW - START_TS))

  # QEMU chet som?
  if ! kill -0 "${QPID}" 2>/dev/null; then
    set +e; wait "${QPID}"; RC=$?; set -e
    if [ "${RC}" -eq 124 ] || [ "${RC}" -eq 137 ]; then
      finish "FAIL" "QEMU bi hard-timeout giet sau khi thoat vong cho (khong toi desktop)" 4
    elif [ "${RC}" -ne 0 ]; then
      finish "FAIL" "QEMU thoat som voi ma loi ${RC} (xem qemu.stderr.log) — boot hong" 4
    else
      finish "FAIL" "QEMU tu thoat (exit 0) truoc khi dat desktop-ready — khong toi desktop" 4
    fi
  fi

  # fail-fast tu serial (neu host co console=ttyS0; mac dinh Pha 1 thuong rong)
  if grep -qiE 'Kernel panic|Emergency Mode|Entering emergency|Failed to mount .*(live|filesystem)|Give root password' "${SERIAL}" 2>/dev/null; then
    screendump_png "${OUT_DIR}/shots/frame_fail_$(printf '%03d' "${FRAMES}").png" || true
    finish "FAIL" "serial bao panic/emergency/khong mount duoc rootfs — boot hong" 4
  fi
  if grep -qiE 'Reached target (Graphical Interface|graphical\.target|Graphical)' "${SERIAL}" 2>/dev/null; then
    SERIAL_GRAPHICAL=1
  fi

  # Tang C: chup + phan tich
  FRAME="${OUT_DIR}/shots/frame_$(printf '%03d' "${FRAMES}").png"
  if screendump_png "${FRAME}"; then
    FRAMES=$((FRAMES + 1))
    MEAN="$(gray_mean "${FRAME}")"; FINAL_MEAN="${MEAN}"
    if [ -z "${BASELINE}" ]; then
      # baseline = KHUNG NON-BLACK dau tien (= boot menu / firmware). Chi khi da co
      # baseline moi tinh "da doi" => tranh coi menu-tu-man-den la "doi".
      if is_nonblack "${MEAN}"; then BASELINE="${FRAME}"; BASELINE_MEAN="${MEAN}"; log "baseline(non-black) @${ELAPSED}s mean=${MEAN}"; fi
    else
      CHG="$(change_frac "${BASELINE}" "${FRAME}")"
      frac_ge "${CHG}" "${MAX_CHANGE}" && MAX_CHANGE="${CHG}"
      SETT="1"; [ -n "${PREV_FRAME}" ] && SETT="$(change_frac "${PREV_FRAME}" "${FRAME}")"
      if is_nonblack "${MEAN}" && frac_ge "${CHG}" "${CHANGE_MIN}" && frac_lt "${SETT}" "${SETTLE_MAX}"; then
        CONSEC=$((CONSEC + 1))
      else
        CONSEC=0
      fi
      PREV_FRAME="${FRAME}"
    fi
  fi

  # Qua MENU boot: bam Enter chon muc mac dinh (Live system) de khoi dong THAT.
  # KHONG "bom Enter mu" nhu iso-shoot cu: chi gui toi da ENTER_MAX lan, va CHI khi
  # man con KET o menu (da co baseline nhung CHUA doi gi). Khi boot chay (man da doi)
  # thi dung gui. Phong khi ISO khong tu auto-boot (vd GRUB cho Enter mai) + de test
  # duoc toi desktop ngay ca tren ban iso-20261217 chua co fix auto-boot.
  if [ -n "${BASELINE}" ] && frac_lt "${MAX_CHANGE}" "${CHANGE_MIN}" && [ "${ENTER_SENT}" -lt "${ENTER_MAX}" ]; then
    python3 "${QMP_PY}" "${QMP_SOCK}" sendkey ret >/dev/null 2>&1 || true
    ENTER_SENT=$((ENTER_SENT + 1))
    log "menu boot: gui Enter #${ENTER_SENT}/${ENTER_MAX} (chon muc mac dinh de boot)"
  fi

  # dieu kien READY
  if [ "${SERIAL_GRAPHICAL}" -eq 1 ] && is_nonblack "${FINAL_MEAN}"; then
    READY_SECONDS="${ELAPSED}"
    finish "PASS" "serial 'Reached target graphical' + man non-black (tin hieu manh)" 0
  fi
  if [ "${CONSEC}" -ge "${CONSEC_NEEDED}" ]; then
    READY_SECONDS="${ELAPSED}"
    finish "PASS" "man non-black + da doi khoi boot-baseline (max_change=${MAX_CHANGE}) + da lang ${CONSEC} lan — desktop-ready (chi bao Tang C)" 0
  fi

  # het ready-timeout
  if [ "${ELAPSED}" -ge "${READY_TIMEOUT}" ]; then
    screendump_png "${OUT_DIR}/shots/frame_final.png" || true
    if [ -z "${BASELINE}" ]; then
      finish "FAIL" "het ${READY_TIMEOUT}s: man hinh DEN suot (mean<=${BLACK_MEAN_MAX}) — khong ve gi" 4
    elif frac_lt "${MAX_CHANGE}" "${CHANGE_MIN}"; then
      finish "FAIL" "het ${READY_TIMEOUT}s: man hinh KHONG DOI khoi boot-baseline (max_change=${MAX_CHANGE}<${CHANGE_MIN}) — KET boot menu (lop false-green 06/11)" 4
    else
      finish "FAIL" "het ${READY_TIMEOUT}s: man co doi (max_change=${MAX_CHANGE}) nhung khong lang on dinh thanh desktop trong gio hen" 4
    fi
  fi

  sleep "${POLL_INTERVAL}"
done
