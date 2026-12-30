# Bash interactivo de Kitty
if [[ -r "$HOME/.bashrc" ]]; then builtin source "$HOME/.bashrc"; fi
[[ $- == *i* && -n $KITTY_WINDOW_ID ]] || return 0
_tuf_fuji_dir=$(dirname -- "$BASH_SOURCE")
function fuji() {
    command python3 -B "$_tuf_fuji_dir/fuji.py" bash
}
if command -v starship >/dev/null 2>&1; then
    export STARSHIP_CONFIG="$_tuf_fuji_dir/fuji.toml"
    if ! declare -F starship_precmd >/dev/null && ! declare -F __starship_precmd >/dev/null; then
        eval "$(command starship init bash)"
    fi
else
    PS1='\[\e[1;94m\]\w\[\e[0m\]  \[\e[1;95m\]❯\[\e[0m\] '
fi
if [[ -t 1 && -z $TMUX && -z $STY && ! -e "$_tuf_fuji_dir/silencio" ]]; then fuji; fi
