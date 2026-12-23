# PyPoE - RePoE Fork Fork

Collection of Python Tools for [Path of Exile](https://www.pathofexile.com/).

As of Aug 2021, the PoE Wiki project had forked from [RePoE](https://github.com/brather1ng/RePoE) which itself was a fork of the discontinued [OmegaK2/PyPoE](https://github.com/OmegaK2/PyPoE) repo. When the original RePoE stopped being maintained a fork was made of the project which for a while used the Wiki's fork and submitted prs back but eventually diverged enough to become another distinct fork.


## How does this work?

Each new Path of Exile league has an updated game data file, which has to be parsed out and mined for information about the items, monsters, league mechanics and changes to the core and secondary/tertiary game mechanics which then need to make their way into the [PoE Wiki](https://www.poewiki.net).

These tools rely on specification files which are able to parse and read the `*.dat` files contained in the main game data file in order to determine what type of data holds what value at any given time and how to translate this into a format the Wiki can understand. These change patch to patch and have to be updated.

## Running the export

Instructions in this file are not maintained, see the [poe1](https://github.com/repoe-fork/repoe-fork.github.io/blob/master/.github/workflows/export.yml) or [poe2](https://github.com/repoe-fork/poe2/blob/master/.github/workflows/export.yml) for currently working export steps.


## Credits - People
--------
* [Grinding Gear Games](http://www.grindinggear.com/) - they created many of the file formats and [Path of Exile](https://www.pathofexile.com/) obviously, so do not reuse their files anywhere without their permission and support them if you are able to :)
* [OmegaK2](https://github.com/OmegaK2) - Original developer of PyPoE
* [brather1ng](https://github.com/brather1ng) - For the updated fork
* [Chriskang](http://pathofexile.gamepedia.com/User:Chriskang) and the original [VisualGGPK2](http://pathofexile.gamepedia.com/User:Chriskang/VisualGGPK2)
* [chuanhsing](https://www.reddit.com/u/chuanhsing) ([poedb](http://poedb.tw/us/index.php)) for helping with meaning of certain specification values and retrieving monster stats


## Credits - Libraries
-------
* [pyside2](https://wiki.qt.io/Qt_for_Python) ([pypi](https://pypi.org/project/PySide2/))
* [configobj](http://www.voidspace.org.uk/python/configobj.html) ([pypi](https://pypi.org/project/configobj/))
* colorama ([pypi](https://pypi.org/project/colorama/))
* sphinx ([pypi](https://pypi.org/project/sphinx/))
* pytest ([pypi](https://pypi.org/project/pytest/))
* PyOpenGL ([pypi](https://pypi.org/project/PyOpenGL/))
* tqdm ([pypi](https://pypi.org/project/tqdm/))
* graphviz ([pypi](https://pypi.org/project/graphviz/))
* mwclient ([pypi](https://pypi.org/project/mwclient/))
* mwclientparserfromhell ([pypi](https://pypi.org/project/mwparserfromhell/))
* rapidfuzz ([pypi](https://pypi.org/project/rapidfuzz/))
* pydds ([pypi](https://pypi.org/project/pydds/))
* pyooz ([pypi](https://pypi.org/project/pyooz/))
