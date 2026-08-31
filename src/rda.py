"""Minimal reader for R .rda / .RData files (serialization format 2, XDR).
Enough to pull a data.frame out without needing R or pyreadr.
"""
import gzip, struct, io

NILVALUE, REFSXP, ALTREP = 254, 255, 238
SYMSXP, LISTSXP, CHARSXP = 1, 2, 9
LGLSXP, INTSXP, REALSXP, STRSXP, VECSXP = 10, 13, 14, 16, 19
NA_INT = -2147483648


class RReader:
    def __init__(self, buf):
        self.b = buf
        self.i = 0
        self.refs = []

    def int(self):
        v = struct.unpack_from(">i", self.b, self.i)[0]
        self.i += 4
        return v

    def dbl(self):
        v = struct.unpack_from(">d", self.b, self.i)[0]
        self.i += 8
        return v

    def raw(self, n):
        s = self.b[self.i:self.i + n]
        self.i += n
        return s

    def flags(self):
        f = self.int()
        return {
            "type": f & 255,
            "obj": bool(f & 256),
            "attr": bool(f & 512),
            "tag": bool(f & 1024),
            "ref": f >> 8,
        }

    def read(self):
        fl = self.flags()
        t = fl["type"]

        if t == NILVALUE:
            return None
        if t == REFSXP:
            idx = fl["ref"]
            if idx == 0:
                idx = self.int()
            return self.refs[idx - 1]
        if t in (253, 252, 251, 242, 241):      # env / missing sentinels
            return None

        if t == SYMSXP:
            name = self.read()
            self.refs.append(name)
            return name

        if t == CHARSXP:
            n = self.int()
            if n == -1:
                return None
            return self.raw(n).decode("latin-1")

        if t == LISTSXP:
            out = {}
            while True:
                tag = self.read() if fl["tag"] else None
                if fl["attr"]:
                    self.read()
                val = self.read()
                if tag is not None:
                    out[tag] = val
                fl = self.flags()
                if fl["type"] == NILVALUE:
                    return out
                if fl["type"] != LISTSXP:
                    return out

        if t == ALTREP:
            info = self.read()
            state = self.read()
            self.read()                          # attributes slot
            cls = info[0] if isinstance(info, list) and info else ""
            if "compact_intseq" in str(cls) and isinstance(state, list):
                n, start, step = int(state[0]), int(state[1]), int(state[2])
                return list(range(start, start + n * step, step))
            return state

        if t in (INTSXP, LGLSXP, REALSXP, STRSXP, VECSXP):
            n = self.int()
            if t in (INTSXP, LGLSXP):
                vals = list(struct.unpack_from(">%di" % n, self.b, self.i))
                self.i += 4 * n
                vals = [None if v == NA_INT else v for v in vals]
            elif t == REALSXP:
                vals = list(struct.unpack_from(">%dd" % n, self.b, self.i))
                self.i += 8 * n
            else:
                vals = [self.read() for _ in range(n)]
            if fl["attr"]:
                attrs = self.read()
                return {"__values__": vals, "__attrs__": attrs}
            return vals

        raise ValueError("unhandled SEXP type %d at byte %d" % (t, self.i))


def _decompress(path):
    with open(path, "rb") as f:
        head = f.read(2)
    opener = gzip.open if head == b"\x1f\x8b" else open
    with opener(path, "rb") as f:
        return f.read()


def read_rda(path):
    data = _decompress(path)
    # skip "RDX2\n" / "RDX3\n" magic then "X\n"
    j = data.index(b"X\n") + 2
    r = RReader(data[j:])
    r.int(); r.int(); r.int()                     # format + writer + min reader version
    if data[:5] == b"RDX3\n":
        r.raw(r.int())                            # native encoding string
    return r.read()


def to_frame(obj):
    """Turn the parsed R object into a pandas DataFrame."""
    import pandas as pd

    vals = obj["__values__"] if isinstance(obj, dict) else obj
    attrs = obj.get("__attrs__", {}) if isinstance(obj, dict) else {}
    names = attrs.get("names")
    if isinstance(names, dict):
        names = names["__values__"]

    cols = {}
    for name, col in zip(names, vals):
        if isinstance(col, dict):                 # has attributes -> probably a factor
            cvals = col["__values__"]
            cattrs = col.get("__attrs__", {})
            levels = cattrs.get("levels")
            if isinstance(levels, dict):
                levels = levels["__values__"]
            if levels:
                cols[name] = [None if v is None else levels[v - 1] for v in cvals]
            else:
                cols[name] = cvals
        else:
            cols[name] = col
    return pd.DataFrame(cols)


if __name__ == "__main__":
    import sys
    obj = read_rda(sys.argv[1])
    if isinstance(obj, dict) and "__values__" not in obj:
        name = list(obj.keys())[0]
        print("object:", name)
        obj = obj[name]
    df = to_frame(obj)
    print(df.shape)
    print(df.head())
    if len(sys.argv) > 2:
        df.to_csv(sys.argv[2], index=False)
        print("wrote", sys.argv[2])