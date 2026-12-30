# Fish interactivo de Kitty
status is-interactive; or return
set -g fish_greeting ""
set -g _tuf_fuji_dir (path dirname (status filename))
function fuji --description 'Información de TUF Frost'
    command python3 -B "$_tuf_fuji_dir/fuji.py" fish
end
if type -q starship
    set -gx STARSHIP_CONFIG "$_tuf_fuji_dir/fuji.toml"
    if not functions fish_prompt | string match -q "*starship*"
        command starship init fish | source
    end
else
    function fish_prompt
        set_color --bold brblue
        printf '%s  ' (prompt_pwd)
        set_color --bold brmagenta
        printf '❯ '
        set_color normal
    end
end
if isatty stdout; and not set -q TMUX; and not set -q STY; and not test -e "$_tuf_fuji_dir/silencio"
    fuji
end
