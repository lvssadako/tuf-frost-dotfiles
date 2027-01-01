"""Compilación local de Spotifast Frost para Fedora. No modifica /usr/bin."""
import argparse, os, json, sys, tempfile, hashlib, subprocess, shutil, re
from pathlib import Path

HOME = Path.home()
TAG = 'v0.19.0'
REV = '1ae9b885c04631aafaa3009867d90456f141658a'
REMOTE = 'https://github.com/crmne/spotifast.git'
DATA = HOME/'.local/share/spotifast-teto-main'
CACHE = HOME/'.cache/spotifast-teto-build'
SRC = CACHE/'v0.19.0'
EXE = DATA/'spotifast'
ENTRY = HOME/'.local/share/applications/spotifast-teto.desktop'
OWN = DATA/'instalado.json'
def say(*args):print(*args,flush=True)
def run(*a,**kw):subprocess.run([str(v) for v in a],check=True,**kw)
def output(*a):return subprocess.check_output([str(v) for v in a],text=True).strip()
def digest(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def resource(name):
    base=Path(__file__).resolve().parent
    if name.startswith('source/assets/frost/'):
        file=Path(name).name
        key=file.split('.')[0].split('-')[0]
        return (base.parent/'modules/teto/Pictures/wallpapers'/('tuf-'+key)/file).read_bytes()
    if name.startswith('source/assets/teto/'):
        catalog=Path('Pictures/wallpapers/tuf-kasane-teto')
        file={'Tokio.png':'01-Tokio.png','Estudio.png':'09-Teto-Estudio.png',
              'Luna.jpg':'02-Crimson-Moon.jpg','Atardecer.png':'03-Haikyo.png'}[Path(name).name]
        for location in (base.parent/'modules/teto', base.parent/'privado', HOME):
            candidate=location/catalog/file
            if candidate.is_file(): return candidate.read_bytes()
        raise ValueError('Falta '+file+'. Ejecuta ./frost media antes de compilar.')
    return (base/name).read_bytes()
def write(path,data,mode=0o644):
    if path.is_symlink(): raise ValueError('No se reemplazará el enlace '+str(path))
    path.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=path.parent,delete=False) as f:
        f.write(data)
    os.chmod(f.name,mode)
    os.replace(f.name,path)
def stage(root):
    manifest=json.loads(resource('manifest.json'))
    for name,item in manifest.items():
        if Path(name).is_absolute() or '..' in Path(name).parts or not name.startswith(('src/','assets/teto/','assets/frost/')):
            raise ValueError('Ruta no válida en el manifiesto.')
        path=root/name
        if path.is_symlink() or not path.resolve().is_relative_to(root.resolve()):
            raise ValueError('El árbol contiene un enlace inesperado.')
        if (digest(path) if path.exists() else None) not in (item['before'],item['after'],item.get('previous',item['before'])):
            raise ValueError('El código local difiere de v0.19.0. Se conservó '+str(path))
        if hashlib.sha256(resource('source/'+name)).hexdigest()!=item['after']:
            raise ValueError('Revisa el paquete. No coincide '+name)
    for name,item in manifest.items():
        path=root/name
        if not path.exists() or digest(path)!=item['after']:
            write(path,resource('source/'+name))
    say('Fuentes de Teto verificadas y preparadas en',root)
def get_source():
    CACHE.mkdir(parents=True,exist_ok=True)
    if not SRC.exists():
        with tempfile.TemporaryDirectory(dir=CACHE) as tmp:
            root=Path(tmp)/'spotifast'
            say('Descargando el código de Spotifast',TAG)
            run('git','clone','--depth','1','--branch',TAG,'--single-branch',REMOTE,root)
            verify(root)
            root.rename(SRC)
    verify(SRC)
    stage(SRC)
def verify(root):
    if not (root/'.git').is_dir() or root.is_symlink() or output('git','-C',root,'rev-parse','HEAD')!=REV:
        raise ValueError('Se esperaba la revisión oficial '+REV+'. Revisa '+str(root))
    if not (root/'build.rs').exists() or not (root/'Cargo.lock').is_file():
        raise ValueError('Descarga de las fuentes incompleta. Revisa '+str(root))
def offline_test():
    with tempfile.TemporaryDirectory() as work:
        root=Path(work)
        for name in ('source/src/ui/teto/layout.rs','tests/layout.rs'):
            write(root/name,resource(name))
        run('rustc','--edition=2024','--test',root/'tests/layout.rs','-o',root/'layout')
        run(root/'layout')
def packages(install):
    tools={'rustc':'rust','cargo':'cargo','git':'git','cmake':'cmake','clang':'clang','g++':'gcc-c++','make':'make','pkg-config':'pkgconf-pkg-config','perl':'perl'}
    missing=[pkg for tool,pkg in tools.items() if not shutil.which(tool)]
    for key,pkg in [('alsa','alsa-lib-devel'),('libpipewire-0.3','pipewire-devel'),('xkbcommon','libxkbcommon-devel'),('wayland-client','wayland-devel'),('gl','libglvnd-devel')]:
        if not shutil.which('pkg-config') or subprocess.run(['pkg-config','--exists',key]).returncode:missing.append(pkg)
    if not Path('/usr/lib64/libclang.so').exists():missing.append('clang-devel')
    if missing:
        command=['sudo','dnf','install',*missing]
        if not install:sys.exit('Faltan dependencias. Repite con --fedora o ejecuta '+ ' '.join(command))
        say('DNF te mostrará los cambios antes de instalarlos. Solo se usa sudo para las dependencias.')
        run(*command)
    version=output('rustc','--version')
    if tuple(map(int,re.search(r'(\d+)\.(\d+)',version).groups()))<(1,98):
        sys.exit('Spotifast necesita Rust 1.98 o posterior.')
def desktop():
    path=str(EXE).replace('%','%%').replace('\\','\\\\').replace('"','\\"')
    return f"""[Desktop Entry]
Name=Spotifast Frost
Comment=Biblioteca con fondos de Frost Modes y paneles de cristal
Type=Application
Exec="{path}"
Icon=spotifast
StartupWMClass=spotifast
Terminal=false
Categories=AudioVideo;Audio;Player;Music;
""".encode()
def install(binary):
    old=json.loads(OWN.read_text()) if OWN.is_file() else {}
    for file in (EXE,ENTRY):
        if file.is_symlink() or (file.exists() and digest(file)!=old.get(str(file))):
            sys.exit('Se conservó el archivo local diferente '+str(file))
    write(EXE,binary.read_bytes(),0o755)
    write(ENTRY,desktop())
    write(OWN,json.dumps({str(p):digest(p) for p in (EXE,ENTRY)}).encode())
    say('Instalado como Spotifast Frost. Cierra la versión que esté abierta con Ctrl+Q y abre Spotifast Frost desde el lanzador.')
    say('Si aparece el minirreproductor, pulsa Ctrl+M. En Ajustes → Apariencia busca Frost Modes.')
def uninstall():
    if not OWN.is_file():sys.exit('No hay una instalación registrada.')
    old=json.loads(OWN.read_text())
    for file in (EXE,ENTRY):
        if file.is_file() and not file.is_symlink() and digest(file)==old.get(str(file)):file.unlink()
        elif file.exists():say('Se conservó',file)
    OWN.unlink()
    say('Se conservaron el RPM, el perfil y la carpeta de compilación',CACHE)
def fix_projectm(target):
    # Some Fedora CMake versions install to lib64. projectm-sys 1.2.3
    # passes only OUT_DIR/lib to rustc. Match either Cargo build layout.
    added = 0
    build = target/'release/build'
    for pattern in ('projectm-sys/*/out','projectm-sys-*/out'):
        for out in build.glob(pattern):
            lib = out/'lib'
            name = 'libprojectM-4.a'
            archive = out/'lib64'/name
            if not archive.is_file() or (lib/name).is_file():
                continue
            if (out.resolve()!=out.absolute() or archive.resolve()!=archive.absolute()
                    or lib.is_symlink() or (lib/name).is_symlink()):
                raise ValueError('Se conservó un enlace inesperado en '+str(out))
            with archive.open('rb') as f:
                if f.read(8)!=b'!<arch>\n':
                    raise ValueError('Archivo estático de projectM no válido en '+str(out))
            lib.mkdir(exist_ok=True)
            (lib/name).symlink_to('../lib64/'+name)
            added += 1
            say('projectM localizado en lib64. Enlace creado en',lib)
    return added
def cargo_step(env,*args):
    target = Path(env['CARGO_TARGET_DIR'])
    fix_projectm(target)
    try:
        run('cargo',*args,cwd=SRC,env=env)
    except subprocess.CalledProcessError:
        if not fix_projectm(target):
            raise
        say('Reanudando Cargo con la ruta corregida de projectM.')
        run('cargo',*args,cwd=SRC,env=env)
def main():
    p=argparse.ArgumentParser(description='Spotifast Frost 0.19.0 para Fedora')
    p.add_argument('--fedora',action='store_true',help='Instalar con DNF las dependencias de desarrollo que falten')
    g=p.add_mutually_exclusive_group()
    g.add_argument('--uninstall',action='store_true',help='Retirar solo el binario y el lanzador personales')
    g.add_argument('--prueba',action='store_true',help='Ejecutar pruebas de encuadre locales sin conexión')
    g.add_argument('--fuente',action='store_true',help='Preparar el repositorio y los cambios sin compilar')
    g.add_argument('--completo',action='store_true',help='Además, ejecutar las pruebas integradas de Rust')
    a=p.parse_args()
    if os.geteuid()==0:sys.exit('Ejecuta con tu usuario, sin sudo delante de python3.')
    if a.uninstall:return uninstall()
    if a.prueba:return offline_test()
    for image in ('Luna.jpg','Atardecer.png'): resource('source/assets/teto/'+image)
    if a.fuente:return get_source()
    packages(a.fedora)
    offline_test()
    get_source()
    env=dict(os.environ)
    env.update(CARGO_TARGET_DIR=str(CACHE/'target'),CARGO_PROFILE_RELEASE_LTO='off',
               CARGO_PROFILE_RELEASE_CODEGEN_UNITS='12',CARGO_BUILD_JOBS='3',
               CMAKE_BUILD_PARALLEL_LEVEL='3',CARGO_NET_RETRY='4')
    say('Compilando para tu equipo. La primera compilación descarga las dependencias y puede tardar.')
    cargo_step(env,'build','--release','--locked','--bin','spotifast')
    if a.completo:cargo_step(env,'test','--release','--locked','--lib','ui::teto::')
    binary=CACHE/'target/release/spotifast'
    if '0.19.0' not in output(binary,'--version'):sys.exit('La versión compilada no coincide.')
    install(binary)
if __name__=='__main__':
    try:main()
    except (OSError,ValueError,subprocess.CalledProcessError) as e:
        sys.exit('No se completó la operación. '+str(e))
