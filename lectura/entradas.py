EXTENSIONS = {".wav", ".ogg", ".flac", ".mp3", ".aif", ".aiff", ".opus"}


def locales(folder):
    return (
        p
        for p in sorted(folder.iterdir())
        if p.is_file() and not p.is_symlink() and p.suffix.lower() in EXTENSIONS
    )
