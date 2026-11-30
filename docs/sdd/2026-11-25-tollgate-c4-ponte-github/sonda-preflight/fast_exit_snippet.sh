# Prototipo dello scan (non è il codice del Task 2): uscita rapida di PreToolUse per Read e Grep.
if [ "$EVENT" = "PreToolUse" ]; then
  FT="$(json_str tool_name)"
  case "$FT" in
    Read|Grep)
      if [ "$FT" = Read ]; then FP="$(json_str file_path)"; else FP="$(json_str path)"; fi
      FC="$(json_str cwd)"
      case "$FP" in "") FP="$FC" ;; /*) ;; *) FP="$FC/$FP" ;; esac
      while :; do
        case "$FP" in
          *"/./"*) FP="${FP//\/.\//\/}" ;;
          *"//"*) FP="${FP//\/\//\/}" ;;
          *) break ;;
        esac
      done
      case "$FP" in *".config/tollgate"*|*"board-token"*) ;; *) exit 0 ;; esac ;;
  esac
fi
