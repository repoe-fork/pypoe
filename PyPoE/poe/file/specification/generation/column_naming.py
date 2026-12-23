import re


class UnknownColumnNameGenerator:
    _count = 0

    def next_name(self, column) -> str:
        self._count += 1
        return f"GeneratedDoNotUse{self._count}"


def common_aliases(name: str):
    for suffix in ["Key", "Keys", "sKey", "sKeys", "esKey", "esKeys", "s"]:
        if name.endswith(suffix):
            yield name.removesuffix(suffix)
        m = re.match(r"^(.*\D)(\d+)$", name)
        if m and m.group(1).endswith(suffix):
            yield m.group(1).removesuffix(suffix) + m.group(2)
