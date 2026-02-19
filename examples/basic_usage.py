from docwarp import APILifeCycle, DocWarp

doc = DocWarp(sections=[("Cli Examples", "cli")])
api = APILifeCycle()


@doc.section("cli", "mycli run --help")
@doc.section("Cli Examples", "mycli run --help")
@api.changed("1.1.0", "Now supports keyword-only options")
@api.added("1.0.0", "Initial release")
def run() -> None:
    """Run command.

    Parameters
    ----------
    None

    Returns
    -------
    None
    """


if __name__ == "__main__":
    print(run.__doc__)
