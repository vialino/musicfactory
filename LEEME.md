# Music Factory en español

[Descargar el instalador para Windows](https://github.com/vialino/musicfactory/releases/download/v1.1.0/Install-Music-Factory.cmd)

Haz doble clic en el archivo descargado. Es un script sin firma. Revisa los avisos de Windows. El instalador comprueba el archivo de la aplicación, prepara Python y las bibliotecas de sonido y ejecuta las pruebas. Necesita conexión a internet para la instalación. Si hace falta, usa WinGet para instalar Python 3.12 en tu cuenta.

El estudio se abre en el navegador. Mantén abierta la ventana de la terminal mientras lo uses. Para volver a abrirlo, busca **Music Factory 1.1.0** en el menú Inicio. Si ya tenías una versión anterior, guarda tu proyecto y cierra su servidor antes de iniciar la nueva. La instalación se guarda en `%LOCALAPPDATA%\MusicFactory\1.1.0`.

En macOS o Linux, descomprime el [archivo de la aplicación](https://github.com/vialino/musicfactory/releases/download/v1.1.0/MusicFactory-1.1.0.zip) y ejecuta `python3.12 launch.py` desde la carpeta que contiene launch.py. También puedes usar Python 3.11. Añade `--basic` para omitir las descargas de instrumentos opcionales.

## Idioma y proyectos

El estudio usa el idioma del navegador la primera vez. Puedes cambiar entre **Español** e **English** en la barra superior sin cerrar el proyecto. El navegador recuerda tu elección. Los títulos y las letras se conservan en su idioma original.

1. Pulsa **Nueva canción** y elige el tempo y los compases.
2. Elige una pista y pulsa **Editar notas** o **Importar MIDI o audio**. La guitarra eléctrica FreePats ya está incluida.
3. Para cantar, usa auriculares, selecciona **Voz** y pulsa **Grabar**. El navegador te pedirá permiso para usar el micrófono.
4. **Guardar proyecto** incluye la letra, las grabaciones y las tomas anteriores. El navegador guarda automáticamente una sola sesión. Para compartir únicamente la mezcla, usa **Exportar WAV**.

## Componer con Codex

Abre en Codex la carpeta de instalación si no se abre automáticamente. No hace falta configurar MCP. Prueba esta petición.

> Usa $music-factory para crear ocho compases de pop a 110 BPM con guitarra, bajo y batería. Entrégame el proyecto editable y una mezcla en WAV. Respóndeme en español.

Si la habilidad no aparece, pide a Codex que lea `.agents/skills/music-factory/SKILL.md`. El cliente de IA puede enviar tus instrucciones a su proveedor. No incluyas material privado que no quieras compartir.

Consulta los [créditos de los instrumentos](CREDITOS.md) y el [modelo de amenazas en inglés](SECURITY.md).
