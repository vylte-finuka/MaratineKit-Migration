#!/usr/bin/env python3
r"""
Générateur Maratine pour les projets Swift / UIKit purs (sans Expo ni React Native).

Lit un projet Xcode natif (.swift, .storyboard, .xib, .xcassets) et écrit une app
Slura (.marep) : chaque UIViewController devient un écran, chaque contrôle UIKit
devient le contrôle équivalent du kit ShiUI, et le code Swift des actions est traduit
en Maratine.

Traduit :
  contrôles   UILabel, UIButton, UITextField, UITextView, UISwitch, UISlider, UIStepper,
              UISegmentedControl, UIProgressView, UIImageView, UITableView (tableaux constants)
  code        variables Int / Double / Bool / String, if, guard, switch, for, while,
              fonctions, chaînes interpolées, UIAlertController, UserDefaults (nombres et
              booléens), navigation (push, present, segue, dismiss), presse-papiers
  liens       addTarget, UIAction, @IBAction, @IBOutlet, segues

Ce qui n'a pas d'équivalent n'est JAMAIS remplacé par une fausse fonction : la ligne
Swift est laissée en commentaire « NON TRADUIT » et listée dans <App>_rapport.md.

Mise en page : les contraintes Auto Layout ne sont pas reproduites. Les contrôles sont
empilés dans l'ordre d'ajout à la vue, sur la grille du kit.

Règles Maratine suivies : modules sans état (tout vit dans WinState, 64 emplacements
par fenêtre), chaînes dans des tampons de 256 octets, nombres à virgule en millièmes.

Usage :
    python generate_mara_from_uikit.py <projet_swift> [dossier_de_sortie]
        --name NOM      nom de l'app (défaut : nom du projet Xcode)
        --main CLASSE   premier écran (défaut : écran initial du storyboard)
        --force         remplace une app <NOM>.marep déjà présente
        --strict        code de sortie 1 s'il reste du code non traduit
        --build         compile ensuite avec « marai build »
"""

import argparse
import re
import shutil
import struct
import subprocess
import sys
import xml.etree.ElementTree as ET
import zlib
from collections import namedtuple
from pathlib import Path

DEFAULT_OUTPUT_DIR = "."
SKIP_DIRS = {"Pods", "Carthage", "build", "DerivedData", ".build", ".git", "node_modules"}

# --------------------------------------------------------------------------- #
# Tables UIKit
# --------------------------------------------------------------------------- #

KINDS = {
    "UILabel": "label", "UIButton": "button", "UITextField": "field", "UITextView": "field",
    "UISearchBar": "field", "UISwitch": "switch", "UISlider": "slider", "UIStepper": "stepper",
    "UISegmentedControl": "segments", "UIProgressView": "progress", "UIImageView": "image",
    "UITableView": "table",
}
SB_KINDS = {
    "label": "label", "button": "button", "textField": "field", "textView": "field",
    "searchBar": "field", "switch": "switch", "slider": "slider", "stepper": "stepper",
    "segmentedControl": "segments", "progressView": "progress", "imageView": "image",
    "tableView": "table",
}
# Vues sans équivalent dans le kit : signalées si le projet s'en sert.
UNSUPPORTED_VIEWS = {
    "MKMapView", "WKWebView", "UIDatePicker", "UIPickerView", "UICollectionView",
    "UIActivityIndicatorView", "UIPageControl", "UIColorWell", "AVPlayerLayer", "ARSCNView",
}
CONTAINERS = {"UIView", "UIStackView", "UIScrollView", "UIVisualEffectView"}

# Propriété UIKit → état du contrôle.
STATE_PROPS = {
    "text": "text", "isOn": "on", "value": "value", "progress": "value",
    "selectedSegmentIndex": "sel", "isHidden": "hidden", "isEnabled": "enabled",
}
STATE_TYPES = {"text": "str", "on": "bool", "value": "flt", "sel": "int", "hidden": "bool", "enabled": "bool"}
STATE_DEFAULTS = {"text": "", "on": False, "value": 0, "sel": 0, "hidden": False, "enabled": True}
# Lues une fois, à la génération.
CONST_PROPS = {
    "placeholder", "minimumValue", "maximumValue", "stepValue", "numberOfLines",
    "textColor", "textAlignment", "font", "isSecureTextEntry", "image", "accessibilityLabel",
}
# Purement visuelles ou réglées par le kit.
STYLE_PROPS = {
    "backgroundColor", "translatesAutoresizingMaskIntoConstraints", "axis", "spacing",
    "alignment", "distribution", "cornerRadius", "borderWidth", "borderColor", "clipsToBounds",
    "masksToBounds", "contentMode", "tintColor", "onTintColor", "frame", "alpha", "layer",
    "borderStyle", "keyboardType", "returnKeyType", "autocorrectionType", "delegate",
    "dataSource", "autocapitalizationType", "adjustsFontSizeToFitWidth", "minimumScaleFactor",
    "lineBreakMode", "shadowColor", "shadowOpacity", "shadowOffset", "shadowRadius",
    "separatorStyle", "rowHeight", "estimatedRowHeight", "accessoryType", "selectionStyle",
    "isUserInteractionEnabled", "prefersLargeTitles", "modalPresentationStyle", "constant",
    "modalTransitionStyle", "tag", "isActive", "layoutMargins", "contentInset", "configuration",
    "contentEdgeInsets", "isTranslucent", "barTintColor", "accessibilityIdentifier",
}
LAYOUT_CALLS = {
    "addSubview", "addArrangedSubview", "activate", "constraint", "setContentHuggingPriority",
    "setContentCompressionResistancePriority", "layoutIfNeeded", "setNeedsLayout", "register",
    "setNeedsDisplay", "setTitleColor", "bringSubviewToFront", "sendSubviewToBack", "sizeToFit",
    "setCustomSpacing", "insertSubview", "reloadData", "deselectRow", "setBackgroundImage",
    "addConstraint", "addConstraints", "endUpdates", "beginUpdates", "removeConstraint",
}
FONT_STYLES = {
    "largeTitle": 30, "title1": 30, "title2": 26, "title3": 24, "headline": 18, "body": 18,
    "callout": 18, "subheadline": 14, "footnote": 14, "caption1": 12, "caption2": 12,
}
COLORS = {
    "black": "000000", "white": "FFFFFF", "red": "FF3B30", "systemRed": "FF3B30",
    "green": "34C759", "systemGreen": "34C759", "blue": "007AFF", "systemBlue": "007AFF",
    "orange": "FF9500", "systemOrange": "FF9500", "yellow": "FFCC00", "systemYellow": "FFCC00",
    "purple": "AF52DE", "systemPurple": "AF52DE", "systemPink": "FF2D55", "systemTeal": "30B0C7",
    "gray": "8E8E93", "systemGray": "8E8E93", "darkGray": "555555", "lightGray": "AAAAAA",
    "brown": "A2845E", "cyan": "32ADE6", "magenta": "FF00FF",
}
# Symboles SF → icônes livrées avec ShiUI (ShiUI.slasset/icons).
SF_ICONS = {
    "plus": "add", "minus": "remove", "xmark": "close", "checkmark": "check", "trash": "trash",
    "pencil": "edit", "square.and.pencil": "edit", "magnifyingglass": "search", "house": "home",
    "star": "star", "bell": "bell", "calendar": "calendar", "clock": "clock", "folder": "folder",
    "info.circle": "info", "exclamationmark.triangle": "warning", "lock": "lock", "eye": "eye",
    "envelope": "message", "message": "message", "phone": "phone", "wifi": "wifi",
    "square.and.arrow.up": "share", "square.and.arrow.down": "download", "keyboard": "keyboard",
    "arrow.clockwise": "refresh", "ellipsis": "more", "line.horizontal.3": "menu",
    "speaker.wave.2": "volume", "sun.max": "brightness", "battery.100": "battery",
    "airplane": "airplane", "flashlight.on.fill": "torch",
}
MODIFIERS = {
    "public", "private", "fileprivate", "internal", "open", "final", "override", "static",
    "class", "lazy", "weak", "unowned", "mutating", "nonmutating", "required", "convenience",
    "dynamic", "optional", "indirect", "nonisolated",
}
INIT_ROOTS = ("loadView", "awakeFromNib", "viewDidLoad")
APPEAR_ROOTS = ("viewWillAppear", "viewDidAppear")
IGNORED_FUNCS = {
    "viewWillDisappear", "viewDidDisappear", "viewDidLayoutSubviews", "viewWillLayoutSubviews",
    "didReceiveMemoryWarning", "tableView_heightForRowAt", "numberOfSections", "prepare",
    "tableView_numberOfRowsInSection", "tableView_cellForRowAt", "traitCollectionDidChange",
}

# Emplacements WinState réservés par l'app générée.
S_BTN, S_INIT, S_SCREEN, S_SHOWN, S_BACK = 1, 2, 3, 4, 5
S_SCROLL, S_BOTTOM, S_ALERT, S_ALERT_T, S_ALERT_M, S_FOCUS = 6, 9, 10, 11, 12, 13
S_FIRST, S_LAST = 14, 63


# --------------------------------------------------------------------------- #
# Lexer Swift
# --------------------------------------------------------------------------- #

class SwiftError(Exception):
    def __init__(self, msg, line=0):
        super().__init__(msg)
        self.line = line


Tok = namedtuple("Tok", "k v p e line nl")
OPS = ["...", "..<", "===", "!==", "->", "==", "!=", "<=", ">=", "&&", "||", "??",
       "+=", "-=", "*=", "/=", "%="]
RE_NUM = re.compile(r"0x[0-9A-Fa-f_]+|\d[\d_]*(?:\.\d[\d_]*)?(?:[eE][+-]?\d+)?")
RE_ID = re.compile(r"[A-Za-z_$][A-Za-z0-9_$]*|`[^`]+`")
ESCAPES = {"n": "\n", "t": " ", "r": "", "0": "", '"': '"', "'": "'", "\\": "\\"}


def skip_paren(src, i):
    """`i` sur « ( » ; renvoie l'indice qui suit la parenthèse fermante."""
    depth = 0
    while i < len(src):
        c = src[i]
        if c == '"':
            _, i = read_string(src, i, 0)
            continue
        if c == "(":
            depth += 1
        elif c == ")":
            depth -= 1
            if depth == 0:
                return i + 1
        i += 1
    raise SwiftError("parenthèse non fermée")


def read_string(src, i, line):
    """Lit une chaîne ; renvoie ([texte | ("src", code, ligne)], indice suivant)."""
    multi = src.startswith('"""', i)
    i += 3 if multi else 1
    parts, buf = [], []
    while i < len(src):
        if multi and src.startswith('"""', i):
            i += 3
            break
        c = src[i]
        if not multi and c == '"':
            i += 1
            break
        if not multi and c == "\n":
            raise SwiftError("chaîne non fermée", line)
        if c == "\\":
            n = src[i + 1:i + 2]
            if n == "(":
                end = skip_paren(src, i + 1)
                if buf:
                    parts.append("".join(buf))
                    buf = []
                parts.append(("src", src[i + 2:end - 1], line))
                i = end
                continue
            m = re.match(r"u\{([0-9A-Fa-f]+)\}", src[i + 1:i + 12])
            if m:
                buf.append(chr(int(m.group(1), 16)))
                i += 1 + m.end()
                continue
            buf.append(ESCAPES.get(n, n))
            i += 2
            continue
        buf.append(c)
        i += 1
    else:
        raise SwiftError("chaîne non fermée", line)
    if buf:
        parts.append("".join(buf))
    if multi and parts:
        if isinstance(parts[0], str):
            parts[0] = parts[0].lstrip("\n")
        if isinstance(parts[-1], str):
            parts[-1] = parts[-1].rstrip()
    return parts, i


def lex(src, line=1):
    toks, i, nl, n = [], 0, True, len(src)
    while i < n:
        c = src[i]
        if c == "\n":
            line, nl, i = line + 1, True, i + 1
            continue
        if c.isspace() or c == ";":
            nl = nl or c == ";"
            i += 1
            continue
        if src.startswith("//", i):
            j = src.find("\n", i)
            i = n if j < 0 else j
            continue
        if src.startswith("/*", i):
            depth, j = 1, i + 2
            while j < n and depth:
                if src.startswith("/*", j):
                    depth, j = depth + 1, j + 2
                elif src.startswith("*/", j):
                    depth, j = depth - 1, j + 2
                else:
                    j += 1
            line += src.count("\n", i, j)
            i = j
            continue
        if c == '"':
            parts, j = read_string(src, i, line)
            toks.append(Tok("str", parts, i, j, line, nl))
            line += src.count("\n", i, j)
        elif c.isdigit():
            j = RE_NUM.match(src, i).end()
            toks.append(Tok("num", src[i:j].replace("_", ""), i, j, line, nl))
        elif c.isalpha() or c in "_$`":
            m = RE_ID.match(src, i)
            j = m.end() if m else i + 1
            toks.append(Tok("id", src[i:j].strip("`"), i, j, line, nl))
        elif c in "#@":
            m = RE_ID.match(src, i + 1)
            j = m.end() if m else i + 1
            word = src[i + 1:j]
            if c == "#" and word in ("if", "else", "elseif", "endif", "warning", "error"):
                k = src.find("\n", i)
                i = n if k < 0 else k
                continue
            toks.append(Tok("hash" if c == "#" else "attr", word, i, j, line, nl))
        else:
            op = next((o for o in OPS if src.startswith(o, i)), c)
            j = i + len(op)
            toks.append(Tok("op", op, i, j, line, nl))
        i, nl = j, False
    toks.append(Tok("eof", "", n, n, line, True))
    return toks


# --------------------------------------------------------------------------- #
# Parser Swift (expressions, instructions, classes)
# --------------------------------------------------------------------------- #
# Expressions : ("int", n) ("flt", x) ("str", parts) ("bool", b) ("nil",) ("id", nom)
#   ("mem", base | None, nom) ("call", fn, [(étiquette, expr)]) ("idx", base, expr)
#   ("bin", op, a, b) ("un", op, a) ("tern", c, a, b) ("clos", [params], [instr])
#   ("arr", [expr]) ("sel", nom)
# Instructions : (type, ligne, …), voir Parser.statement.

BINARY = {
    "??": 2, "||": 3, "&&": 4, "==": 5, "!=": 5, "<": 5, ">": 5, "<=": 5, ">=": 5,
    "===": 5, "!==": 5, "...": 6, "..<": 6, "+": 7, "-": 7, "*": 8, "/": 8, "%": 8,
}
OPEN, CLOSE = {"(", "[", "{"}, {")", "]", "}"}


class Parser:
    def __init__(self, src, line=1):
        self.src = src
        self.t = lex(src, line)
        self.i = 0
        self.notrail = False

    # ── jetons ──
    @property
    def cur(self):
        return self.t[self.i]

    def ahead(self, k=1):
        return self.t[min(self.i + k, len(self.t) - 1)]

    def adv(self):
        tok = self.t[self.i]
        if tok.k != "eof":
            self.i += 1
        return tok

    def op(self, *vals):
        return self.cur.k == "op" and self.cur.v in vals

    def kw(self, *vals):
        return self.cur.k == "id" and self.cur.v in vals

    def accept(self, val):
        if self.op(val):
            self.i += 1
            return True
        return False

    def expect(self, val):
        if not self.accept(val):
            raise SwiftError(f"« {val} » attendu avant « {self.cur.v} »", self.cur.line)

    def ident(self):
        if self.cur.k != "id":
            raise SwiftError(f"nom attendu avant « {self.cur.v} »", self.cur.line)
        return self.adv().v

    def glued(self):
        """Le jeton courant touche le précédent (a?.b, a!)."""
        return self.i > 0 and self.t[self.i - 1].e == self.cur.p

    def skip_block(self):
        """Saute un groupe ouvert par le jeton courant."""
        depth = 0
        while self.cur.k != "eof":
            tok = self.adv()
            if tok.k == "op" and tok.v in OPEN:
                depth += 1
            elif tok.k == "op" and tok.v in CLOSE:
                depth -= 1
                if depth <= 0:
                    return

    def skip_type(self, stops=("=", "{", ",", ")")):
        depth, start = 0, self.cur.p
        end = start
        first = True
        while self.cur.k != "eof":
            tok = self.cur
            if depth == 0 and not first and tok.nl:
                break
            if depth == 0 and tok.k == "op" and tok.v in stops:
                break
            if tok.k == "op" and tok.v in ("(", "[", "<"):
                depth += 1
            elif tok.k == "op" and tok.v in (")", "]", ">"):
                depth -= 1
            end = tok.e
            first = False
            self.adv()
        return self.src[start:end].strip()

    # ── expressions ──
    def expr(self, level=1):
        left = self.unary()
        while True:
            tok = self.cur
            if tok.k == "id" and tok.v in ("as", "is") and not tok.nl:
                self.adv()
                if self.op("?", "!"):
                    self.adv()
                self.skip_type(("=", "{", ",", ")", "]", "}", "&&", "||", "??", "?", ":", "==", "!="))
                continue
            if tok.k != "op":
                break
            if tok.v == "?" and level <= 1:
                self.adv()
                a = self.expr()
                self.expect(":")
                left = ("tern", left, a, self.expr())
                continue
            p = BINARY.get(tok.v)
            if p is None or p < level or (tok.nl and tok.v == "-"):
                break
            self.adv()
            right = self.expr(p if tok.v == "??" else p + 1)
            left = ("bin", tok.v, left, right)
        return left

    def unary(self):
        if self.op("-", "!", "+", "&", "~"):
            o = self.adv().v
            e = self.unary()
            if o in "&+":
                return e
            if o == "-" and e[0] in ("int", "flt"):
                return (e[0], -e[1])
            return ("un", o, e)
        if self.kw("try", "await"):
            self.adv()
            if self.op("?", "!"):
                self.adv()
            return self.unary()
        return self.postfix(self.primary())

    def primary(self):
        tok = self.cur
        if tok.k == "num":
            self.adv()
            if tok.v.startswith("0x"):
                return ("int", int(tok.v, 16))
            if "." in tok.v or "e" in tok.v.lower():
                return ("flt", float(tok.v))
            return ("int", int(tok.v))
        if tok.k == "str":
            self.adv()
            return ("str", [p if isinstance(p, str) else Parser(p[1], p[2]).expr() for p in tok.v])
        if tok.k == "hash":
            return self.hash_expr()
        if tok.k == "id":
            self.adv()
            if tok.v in ("true", "false"):
                return ("bool", tok.v == "true")
            if tok.v == "nil":
                return ("nil",)
            return ("id", tok.v)
        if tok.k == "op":
            if tok.v == "(":
                self.adv()
                saved, self.notrail = self.notrail, False
                items = []
                while not self.op(")"):
                    if self.cur.k == "id" and self.ahead().k == "op" and self.ahead().v == ":":
                        self.i += 2
                    items.append(self.expr())
                    if not self.accept(","):
                        break
                self.expect(")")
                self.notrail = saved
                return items[0] if len(items) == 1 else ("tuple", items)
            if tok.v == "[":
                self.adv()
                saved, self.notrail = self.notrail, False
                items, pairs = [], False
                while not self.op("]"):
                    if self.accept(":"):
                        pairs = True
                        break
                    items.append(self.expr())
                    if self.accept(":"):
                        pairs = True
                        self.expr()
                    if not self.accept(","):
                        break
                self.expect("]")
                self.notrail = saved
                return ("dict", items) if pairs else ("arr", items)
            if tok.v == "{":
                return self.closure()
            if tok.v == ".":
                self.adv()
                return ("mem", None, self.ident())
            if tok.v == "\\":
                self.adv()
                while self.op(".") or self.cur.k == "id":
                    self.adv()
                return ("keypath",)
        raise SwiftError(f"expression inattendue « {tok.v} »", tok.line)

    def hash_expr(self):
        tok = self.adv()
        if tok.v == "available":
            self.skip_block()
            return ("bool", True)
        if tok.v != "selector":
            raise SwiftError(f"#{tok.v} non géré", tok.line)
        self.expect("(")
        name, depth = "", 1
        while depth and self.cur.k != "eof":
            t = self.adv()
            if t.k == "op" and t.v == "(":
                depth += 1
            elif t.k == "op" and t.v == ")":
                depth -= 1
            elif t.k == "id" and depth == 1:
                name = t.v
        return ("sel", name)

    def args(self):
        self.expect("(")
        saved, self.notrail = self.notrail, False
        out = []
        while not self.op(")"):
            label = None
            if self.cur.k == "id" and self.ahead().k == "op" and self.ahead().v == ":":
                label = self.adv().v
                self.adv()
            out.append((label, self.expr()))
            if not self.accept(","):
                break
        self.expect(")")
        self.notrail = saved
        return out

    def postfix(self, e):
        while True:
            tok = self.cur
            if tok.k != "op":
                return e
            if tok.v == ".":
                self.adv()
                if self.cur.k == "num":
                    raise SwiftError("tuple non géré", tok.line)
                name = self.ident()
                if name == "self":
                    continue
                e = ("id", name) if e == ("id", "self") else ("mem", e, name)
            elif tok.v in ("?", "!") and self.glued() and not (
                    tok.v == "?" and self.ahead().p > tok.e and not self.ahead().nl):
                self.adv()
            elif tok.v == "(" and not tok.nl:
                e = ("call", e, self.args())
            elif tok.v == "[" and not tok.nl:
                self.adv()
                saved, self.notrail = self.notrail, False
                k = self.expr()
                self.expect("]")
                self.notrail = saved
                e = ("idx", e, k)
            elif tok.v == "{" and not tok.nl and not self.notrail and e[0] in ("call", "id", "mem"):
                c = self.closure()
                e = ("call", e[1], e[2] + [(None, c)]) if e[0] == "call" else ("call", e, [(None, c)])
            else:
                return e

    def closure(self):
        self.expect("{")
        saved, self.notrail = self.notrail, False
        params, start = [], self.i
        depth = 0
        while self.cur.k != "eof":              # en-tête « [weak self] (a, b) -> T in »
            tok = self.cur
            if depth == 0 and tok.k == "id" and tok.v == "in":
                self.adv()
                break
            allowed = tok.k in ("id", "attr") or (tok.k == "op" and tok.v in "()[],:?->_.<>")
            if not allowed or (tok.k == "id" and tok.v in ("let", "var", "if", "for", "return", "guard", "switch")):
                params, self.i = [], start
                break
            if tok.k == "op" and tok.v in "([":
                depth += 1
            elif tok.k == "op" and tok.v in ")]":
                depth -= 1
            elif tok.k == "id" and tok.v not in ("weak", "unowned", "self"):
                prev = self.t[self.i - 1]
                if not (prev.k == "op" and prev.v in (":", "->")):
                    params.append(tok.v)
            self.adv()
        body = self.statements()
        self.expect("}")
        self.notrail = saved
        return ("clos", params, body)

    # ── instructions ──
    def block(self):
        self.expect("{")
        saved, self.notrail = self.notrail, False
        out = self.statements()
        self.expect("}")
        self.notrail = saved
        return out

    def statements(self, stop_case=False):
        out = []
        while self.cur.k != "eof" and not self.op("}"):
            if stop_case and self.kw("case", "default"):
                break
            start = self.i
            try:
                out.append(self.statement())
            except SwiftError as err:
                self.i, self.notrail = start, False
                out.append(self.recover(str(err)))
        return out

    def recover(self, why):
        first, depth = self.cur, 0
        end = first.e
        while self.cur.k != "eof":
            tok = self.cur
            if depth == 0 and ((tok.nl and tok is not first) or (tok.k == "op" and tok.v == "}")):
                break
            if tok.k == "op" and tok.v in OPEN:
                depth += 1
            elif tok.k == "op" and tok.v in CLOSE:
                depth -= 1
            end = tok.e
            self.adv()
        return ("unk", first.line, self.src[first.p:end], why)

    def conditions(self):
        saved, self.notrail = self.notrail, True
        out = []
        while True:
            if self.kw("let", "var"):
                self.adv()
                name = self.ident()
                if self.accept(":"):
                    self.skip_type()
                out.append(("bind", name, self.expr() if self.accept("=") else ("id", name)))
            elif self.kw("case"):
                raise SwiftError("if case non géré", self.cur.line)
            else:
                out.append(self.expr())
            if not self.accept(","):
                break
        self.notrail = saved
        return out

    def statement(self):
        tok = self.cur
        line = tok.line
        if tok.k == "attr":
            self.adv()
            return self.statement()
        if tok.k == "id":
            if tok.v in ("let", "var"):
                self.adv()
                items = []
                while True:
                    name = self.ident()
                    typ = self.skip_type() if self.accept(":") else ""
                    val = self.expr() if self.accept("=") else None
                    items.append(("let", line, name, typ, val))
                    if not self.accept(","):
                        break
                if self.op("{") and not self.cur.nl:
                    raise SwiftError("propriété calculée locale non gérée", line)
                return items[0] if len(items) == 1 else ("multi", line, items)
            if tok.v == "if":
                self.adv()
                conds = self.conditions()
                then, other = self.block(), []
                if self.kw("else"):
                    self.adv()
                    other = [self.statement()] if self.kw("if") else self.block()
                return ("if", line, conds, then, other)
            if tok.v == "guard":
                self.adv()
                conds = self.conditions()
                if self.kw("else"):
                    self.adv()
                return ("guard", line, conds, self.block())
            if tok.v == "return":
                self.adv()
                if self.cur.nl or self.op("}"):
                    return ("ret", line, None)
                return ("ret", line, self.expr())
            if tok.v in ("break", "continue"):
                self.adv()
                return (tok.v, line)
            if tok.v == "for":
                self.adv()
                name = self.ident()
                if not self.kw("in"):
                    raise SwiftError("motif de boucle non géré", line)
                self.adv()
                saved, self.notrail = self.notrail, True
                seq = self.expr()
                self.notrail = saved
                if self.kw("where"):
                    raise SwiftError("for … where non géré", line)
                return ("for", line, name, seq, self.block())
            if tok.v == "while":
                self.adv()
                return ("while", line, self.conditions(), self.block())
            if tok.v == "switch":
                self.adv()
                saved, self.notrail = self.notrail, True
                subject = self.expr()
                self.notrail = saved
                self.expect("{")
                cases = []
                while self.kw("case", "default"):
                    pats = None
                    if self.adv().v == "case":
                        pats = [self.expr()]
                        while self.accept(","):
                            pats.append(self.expr())
                    self.expect(":")
                    cases.append((pats, self.statements(stop_case=True)))
                self.expect("}")
                return ("switch", line, subject, cases)
            if tok.v in ("do", "defer", "func", "throw", "repeat", "struct", "class", "enum"):
                raise SwiftError(f"« {tok.v} » non géré", line)
        e = self.expr()
        if self.op("=", "+=", "-=", "*=", "/=", "%="):
            o = self.adv().v
            return ("assign", line, o, e, self.expr())
        return ("expr", line, e)

    # ── déclarations ──
    def file(self, classes, notes, path):
        while self.cur.k != "eof":
            tok = self.adv()
            if tok.k != "id" or tok.v not in ("class", "extension", "struct", "enum", "protocol", "actor"):
                continue
            if self.cur.k != "id" or self.cur.v in ("func", "var", "let"):
                continue
            name = self.ident()
            while self.op("."):
                self.adv()
                name = self.ident()
            head = self.skip_type(("{",)) if not self.op("{") else ""
            while self.cur.k != "eof" and not self.op("{"):
                head += " " + self.adv().v if self.cur.k != "str" else ""
            bases = re.findall(r"\w+", head)
            if tok.v == "struct" and "View" in bases:
                notes.append((path.name, tok.line, f"struct {name}: View", "écran SwiftUI : ce générateur traite UIKit"))
            if tok.v not in ("class", "extension"):
                if self.op("{"):
                    self.skip_block()
                continue
            cls = classes.setdefault(name, SwiftClass(name))
            if tok.v == "class":
                cls.bases, cls.path = bases, path
            self.expect("{")
            self.members(cls, notes, path)

    def members(self, cls, notes, path):
        while self.cur.k != "eof" and not self.accept("}"):
            tok = self.cur
            if tok.k == "attr":
                self.adv()
                if self.op("(") and self.glued():
                    self.skip_block()
                continue
            if tok.k == "id" and tok.v in MODIFIERS and self.ahead().k in ("id", "attr"):
                self.adv()
                continue
            if tok.k == "id" and tok.v in MODIFIERS and self.ahead().v == "(":     # private(set)
                self.adv()
                self.skip_block()
                continue
            start = self.i
            try:
                if tok.k == "id" and tok.v in ("let", "var"):
                    self.member_var(cls, notes, path)
                    continue
                if tok.k == "id" and tok.v == "func":
                    self.member_func(cls, path)
                    continue
            except SwiftError as err:
                self.i, self.notrail = start, False
                unk = self.recover(str(err))
                notes.append((path.name, unk[1], unk[2].split("\n")[0], unk[3]))
                continue
            self.adv()
            if tok.k == "id" and tok.v in ("init", "deinit", "subscript", "struct", "enum", "class", "protocol"):
                while self.cur.k != "eof" and not self.op("{", "}"):
                    self.skip_block() if self.op("(") else self.adv()
                if self.op("{"):
                    self.skip_block()
            elif tok.k == "op" and tok.v in OPEN:
                self.i -= 1
                self.skip_block()

    def member_var(self, cls, notes, path):
        const = self.adv().v == "let"
        line = self.cur.line
        while True:
            name = self.ident()
            typ = self.skip_type().rstrip("?!") if self.accept(":") else ""
            val = self.expr() if self.accept("=") else None
            cls.vars[name] = SwiftVar(name, typ, val, const, line)
            if not self.accept(","):
                break
        if self.op("{") and not self.cur.nl:
            self.skip_block()
            if val is None:
                del cls.vars[name]
            notes.append((path.name, line, f"var {name} {{ … }}", "propriété calculée ou observée : corps ignoré"))

    def member_func(self, cls, path):
        self.adv()
        line, name = self.cur.line, self.adv().v
        if self.op("<"):
            self.skip_type(("(",))
        self.expect("(")
        params = []
        while not self.op(")"):
            if self.cur.k == "attr":
                self.adv()
                continue
            label = self.ident()
            inner = self.ident() if self.cur.k == "id" else label
            self.expect(":")
            params.append((label, inner, self.skip_type().rstrip("?!")))
            if self.accept("="):
                self.expr()
            if not self.accept(","):
                break
        self.expect(")")
        while self.kw("throws", "async", "rethrows"):
            self.adv()
        ret = self.skip_type(("{",)).rstrip("?!") if self.accept("->") else ""
        body = self.block()
        if ret and len(body) == 1 and body[0][0] == "expr":        # retour implicite
            body = [("ret", body[0][1], body[0][2])]
        if name in ("tableView", "collectionView") and len(params) > 1:
            name += "_" + params[1][0]
        cls.funcs[name] = SwiftFunc(name, params, ret, body, line, path)


class SwiftVar:
    def __init__(self, name, typ, val, const, line):
        self.name, self.typ, self.val, self.const, self.line = name, typ, val, const, line


class SwiftFunc:
    def __init__(self, name, params, ret, body, line, path):
        self.name, self.params, self.ret = name, params, ret
        self.body, self.line, self.path = body, line, path


class SwiftClass:
    def __init__(self, name):
        self.name, self.bases, self.path = name, [], None
        self.vars, self.funcs = {}, {}


def walk(node):
    """Tous les tuples d'un arbre (instructions et expressions)."""
    if isinstance(node, tuple):
        yield node
    if isinstance(node, (tuple, list)):
        for child in node:
            yield from walk(child)


def callee(e):
    """Dernier nom de la fonction appelée."""
    if e[0] != "call":
        return ""
    f = e[1]
    return f[1] if f[0] == "id" else f[2] if f[0] == "mem" else ""


def arg(e, label=None, k=0):
    """Argument étiqueté, ou k-ième argument sans étiquette."""
    found = [v for (l, v) in e[2] if l == label]
    return found[k] if k < len(found) else None


# --------------------------------------------------------------------------- #
# Écrans et contrôles
# --------------------------------------------------------------------------- #

class Control:
    def __init__(self, name, kind):
        self.name, self.kind = name, kind
        self.const = {}         # propriétés fixes
        self.state = {}         # propriété → valeur fixe, si elle ne change jamais
        self.slots = {}         # propriété → emplacement WinState
        self.actions = []       # ("fn", nom) | ("clos", instr) | ("go", écran)
        self.changed = []       # actions de saisie (editingChanged)
        self.added = False
        self.cid = 0            # numéro pour le focus

    def label(self):
        s = self.const.get("accessibilityLabel")
        if isinstance(s, str) and s:
            return s
        s = re.sub(r"(Switch|Toggle|Slider|Stepper|Progress|View|Control|Field|Label|Button)$", "", self.name) or self.name
        s = re.sub(r"([a-z0-9])([A-Z])", r"\1 \2", s).replace("_", " ").strip()
        return s[:1].upper() + s[1:].lower()


class Screen:
    def __init__(self, cls):
        self.cls, self.name = cls, cls.name
        self.title = ""
        self.controls = {}
        self.order = []
        self.segues = {}
        self.index = 0
        self.module = ""


def is_controller(cls, classes, seen=()):
    for b in cls.bases:
        if b in ("UIViewController", "UITableViewController"):
            return True
        if b in classes and b not in seen and is_controller(classes[b], classes, seen + (b,)):
            return True
    return False


def control_type(typ, val):
    """Nom de la classe UIKit d'une déclaration (type écrit ou initialiseur)."""
    typ = re.sub(r"[?!\s]", "", typ or "")
    if typ:
        return typ
    if val and val[0] == "call" and val[1][0] == "id":
        return val[1][1]
    return ""


def simple_value(e):
    """Valeur Python d'un littéral, sinon None."""
    if e is None:
        return None
    if e[0] in ("int", "flt", "bool"):
        return e[1]
    if e[0] == "str" and all(isinstance(p, str) for p in e[1]):
        return "".join(e[1])
    return None


def image_ref(e):
    """UIImage(systemName:) → ("sf", nom), UIImage(named:) → ("asset", nom)."""
    if e and e[0] == "call" and callee(e) == "UIImage":
        for label, kind in (("systemName", "sf"), ("named", "asset")):
            v = simple_value(arg(e, label))
            if v:
                return (kind, v)
    return None


def font_size(e):
    if not e or e[0] != "call":
        return None
    for label in ("ofSize", "size"):
        v = simple_value(arg(e, label))
        if isinstance(v, (int, float)):
            return int(v)
    style = arg(e, "forTextStyle")
    if style and style[0] == "mem":
        return FONT_STYLES.get(style[2])
    return None


def parse_storyboard(path, screens, classes, notes):
    """Ajoute les contrôles, liens et segues d'un .storyboard ou .xib. Renvoie l'écran initial."""
    try:
        root = ET.parse(path).getroot()
    except ET.ParseError as err:
        notes.append((path.name, 0, "", f"fichier illisible : {err}"))
        return None
    owners = {}
    found = []
    for tag in ("viewController", "tableViewController"):
        for vc in root.iter(tag):
            found.append((vc, vc.get("customClass") or f"Ecran{len(found) + 1}", vc))
    if not found:                                                   # .xib
        owner = next((p for p in root.iter("placeholder") if p.get("placeholderIdentifier") == "IBFilesOwner"), None)
        view = next(root.iter("view"), None)
        if owner is not None and view is not None and owner.get("customClass"):
            found.append((owner, owner.get("customClass"), view))
    for elem, name, _ in found:
        if name not in screens:
            screens[name] = Screen(classes.setdefault(name, SwiftClass(name)))
        owners[elem.get("id")] = name

    def reach(ident):
        """Écran visé par un segue, à travers un contrôleur de navigation ou d'onglets."""
        for _ in range(4):
            if ident in owners:
                return owners[ident]
            nav = next((n for n in root.iter() if n.get("id") == ident), None)
            seg = next(nav.iter("segue"), None) if nav is not None else None
            if seg is None:
                return None
            ident = seg.get("destination")
        return None

    for elem, name, body in found:
        sc = screens[name]
        sc.title = sc.title or elem.get("title") or ""
        item = elem.find("navigationItem")
        if item is not None and item.get("title"):
            sc.title = item.get("title")
        outlets = {}
        conns = elem.find("connections")
        for o in (conns.findall("outlet") if conns is not None else []):
            outlets[o.get("destination")] = o.get("property")
        for seg in (conns.findall("segue") if conns is not None else []):
            if seg.get("identifier"):
                sc.segues[seg.get("identifier")] = reach(seg.get("destination"))
        for el in body.iter():
            if el.tag not in SB_KINDS:
                continue
            if any(el in list(btn.iter())[1:] for btn in body.iter("tableViewCell")):
                continue                                            # cellule modèle
            cname = outlets.get(el.get("id")) or "sb_" + re.sub(r"\W", "_", el.get("id") or str(len(sc.order)))
            c = sc.controls.setdefault(cname, Control(cname, SB_KINDS[el.tag]))
            if not c.added:
                c.added = True
                sc.order.append(cname)
            read_storyboard_control(el, c)
            links = el.find("connections")
            for a in (links if links is not None else []):
                if a.tag == "action":
                    fn = ("fn", (a.get("selector") or "").split(":")[0])
                    (c.changed if a.get("eventType") == "editingChanged" else c.actions).append(fn)
                elif a.tag == "segue":
                    dest = reach(a.get("destination"))
                    if a.get("identifier"):
                        sc.segues[a.get("identifier")] = dest
                    if dest:
                        c.actions.append(("go", dest))
    return reach(root.get("initialViewController")) if root.get("initialViewController") else None


def read_storyboard_control(el, c):
    get = el.get
    if get("hidden") == "YES":
        c.state["hidden"] = True
    if get("enabled") == "NO":
        c.state["enabled"] = False
    text = get("text")
    if text is None:
        node = next((s for s in el.findall("string") if s.get("key") == "text"), None)
        text = node.text if node is not None else None
    if c.kind == "button":
        state = next((s for s in el.findall("state") if s.get("key") == "normal"), None)
        text = state.get("title") if state is not None else None
        conf = el.find("buttonConfiguration")
        if text is None and conf is not None:
            text = conf.get("title")
    if text is not None:
        c.state["text"] = text
    if get("placeholder"):
        c.const["placeholder"] = get("placeholder")
    if get("numberOfLines"):
        c.const["numberOfLines"] = int(get("numberOfLines"))
    font = el.find("fontDescription")
    if font is not None and font.get("pointSize"):
        c.const["font"] = int(float(font.get("pointSize")))
    if get("textAlignment"):
        c.const["textAlignment"] = get("textAlignment")
    if c.kind == "switch" and get("on"):
        c.state["on"] = get("on") == "YES"
    if get("value") and c.kind in ("slider", "stepper"):
        c.state["value"] = float(get("value"))
    if get("progress"):
        c.state["value"] = float(get("progress"))
    for a, b in (("minValue", "minimumValue"), ("maxValue", "maximumValue"),
                 ("minimumValue", "minimumValue"), ("maximumValue", "maximumValue"), ("stepValue", "stepValue")):
        if get(a):
            c.const[b] = float(get(a))
    if c.kind == "segments":
        c.const["items"] = [s.get("title") or "" for s in el.iter("segment")]
        c.state["sel"] = int(get("selectedSegmentIndex") or 0)
    if get("image"):
        c.const["image"] = ("asset", get("image"))
    if get("catalog") == "system" and get("image"):
        c.const["image"] = ("sf", get("image"))
    if el.find("textInputTraits") is not None and el.find("textInputTraits").get("secureTextEntry") == "YES":
        c.const["isSecureTextEntry"] = True


# --------------------------------------------------------------------------- #
# Traduction Swift → Maratine
# --------------------------------------------------------------------------- #

# Expression traduite : type (int, flt en millièmes, bool, str), code, négation (bool),
# forme (« and » / « or » : à isoler dans une condition composée).
E = namedtuple("E", "t c n k")


def I(code): return E("int", code, "", "")
def F(code): return E("flt", code, "", "")
def T(code): return E("str", code, "", "")
def B(yes, no, k=""): return E("bool", yes, no, k)


def num(n):
    return str(n) if n >= 0 else f"(0 - {-n})"


def mstr(s):
    """Littéral de chaîne Maratine, sur une ligne."""
    s = s.replace("\n", " ").replace("\\", "/").replace('"', "”")
    return f'"{s}"'


def comment(s):
    return re.sub(r"\s+", " ", s).replace("*/", "").strip()[:150]


class Ctx:
    """Contexte d'une opération générée."""

    def __init__(self, gen, screen, indent=1, path=None):
        self.gen, self.sc, self.ind = gen, screen, indent
        self.out = []
        self.locals = {}        # nom → E
        self.alias = {}         # nom → contrôle
        self.alerts = {}        # nom → {title, message, actions}
        self.pushed = {}        # variable → écran
        self.row = None         # indexPath.row
        self.ret = ""
        self.loops = []         # (drapeau de boucle, code du pas)
        self.path = path
        self.line = 0

    def put(self, s):
        self.out.append("    " * self.ind + s)

    def tmp(self, prefix="t"):
        self.gen.seq += 1
        return f"{prefix}{self.gen.seq}"


class Generator:
    def __init__(self, name, screens, classes, notes, assets):
        self.name, self.screens, self.classes = name, screens, classes
        self.notes, self.assets = notes, assets
        self.seq, self.next_slot = 0, S_FIRST
        self.alerts = []        # (écran, titre ok, action ok, titre annuler, action annuler)
        self.used_assets = set()
        self.done = 0           # instructions traduites
        for k, sc in enumerate(screens.values()):
            sc.index = k
            sc.module = "Ecran" + re.sub(r"\W", "", sc.name)

    # ── rapport ──
    def note(self, ctx, line, text, why):
        path = ctx.path or ctx.sc.cls.path
        self.notes.append((path.name if path else ctx.sc.name, line, comment(text), why))

    def slot(self, what):
        if self.next_slot > S_LAST:
            raise SystemExit(f"ERREUR : plus d'emplacement WinState pour {what} "
                             f"({S_LAST - S_FIRST + 1} par fenêtre). Réduire les variables d'état du projet.")
        self.next_slot += 1
        return self.next_slot - 1

    # ── préparation d'un écran ──
    def find_controls(self, sc):
        """Contrôles créés par le code, dans l'ordre où ils sont ajoutés à la vue."""
        cls = sc.cls
        made = [(v.name, v.typ, v.val) for v in cls.vars.values()]
        for f in cls.funcs.values():
            made += [(n[2], n[3], n[4]) for n in walk(f.body) if n and n[0] == "let" and len(n) == 5]
        for name, typ, val in made:
            kind_name = control_type(typ, val)
            if kind_name in UNSUPPORTED_VIEWS:
                self.notes.append((cls.path.name if cls.path else sc.name, 0, f"{name}: {kind_name}", "vue sans équivalent dans ShiUI"))
            if kind_name not in KINDS:
                continue
            c = sc.controls.setdefault(name, Control(name, KINDS[kind_name]))
            if val and val[0] == "call":
                img = image_ref(arg(val, "image"))
                if img:
                    c.const["image"] = img
                items = arg(val, "items")
                if items and items[0] == "arr":
                    c.const["items"] = [simple_value(i) or "" for i in items[1]]
        if "UITableViewController" in cls.bases and "tableView" not in sc.controls:
            c = sc.controls["tableView"] = Control("tableView", "table")
            c.added = True
            sc.order.append("tableView")

        children = {}
        bodies = [v.val for v in cls.vars.values() if v.val] + [f.body for f in cls.funcs.values()]

        def add(parent, node):
            if node and node[0] == "id":
                children.setdefault(parent, []).append(node[1])

        for body in bodies:
            for n in walk(body):
                if not n:
                    continue
                if n[0] == "call":
                    fn = callee(n)
                    base = n[1][1] if n[1][0] == "mem" else None
                    parent = base[1] if base and base[0] == "id" else ""
                    if fn in ("addSubview", "addArrangedSubview", "insertSubview") and n[2]:
                        add(parent, n[2][0][1])
                    if fn == "forEach" and base and base[0] == "arr":
                        for item in base[1]:
                            add("view", item)
                if n[0] == "for" and len(n) == 5 and n[3][0] == "arr":
                    if any(callee(m) in ("addSubview", "addArrangedSubview") for m in walk(n[4]) if m and m[0] == "call"):
                        for item in n[3][1]:
                            add("view", item)
                name = n[2] if n[0] == "let" and len(n) == 5 else None
                if name and n[4] and callee(n[4]) == "UIStackView":
                    arr = arg(n[4], "arrangedSubviews")
                    for item in (arr[1] if arr and arr[0] == "arr" else []):
                        add(name, item)
        for v in cls.vars.values():
            if v.val:
                for n in walk(v.val):
                    if n and n[0] == "call" and callee(n) == "UIStackView":
                        arr = arg(n, "arrangedSubviews")
                        for item in (arr[1] if arr and arr[0] == "arr" else []):
                            add(v.name, item)

        nested = {k for kids in children.values() for k in kids}
        seen = set()

        def flat(parent):
            for k in children.get(parent, []):
                if k in seen:
                    continue
                seen.add(k)
                if k in sc.controls and not sc.controls[k].added:
                    sc.controls[k].added = True
                    sc.order.append(k)
                flat(k)

        for top in ["view", ""] + [p for p in children if p not in nested]:
            flat(top)
        for name, c in sc.controls.items():
            if not c.added:
                c.added = True
                sc.order.append(name)
                self.notes.append((cls.path.name if cls.path else sc.name, 0, name, "ajout à la vue non trouvé : contrôle placé en fin d'écran"))

    def init_functions(self, cls):
        """Fonctions qui ne tournent qu'au chargement de l'écran."""
        calls = {f.name: {callee(n) for n in walk(f.body) if n and n[0] == "call"} for f in cls.funcs.values()}
        targets = {n[1] for f in cls.funcs.values() for n in walk(f.body) if n and n[0] == "sel"}
        targets |= {n[1] for v in cls.vars.values() if v.val for n in walk(v.val) if n and n[0] == "sel"}
        reach = {r for r in INIT_ROOTS if r in cls.funcs}
        while True:
            more = {c for f in reach for c in calls.get(f, ()) if c in cls.funcs} - reach
            more = {m for m in more if m not in targets and all(m not in calls[o] or o in reach or o in more for o in calls)}
            if not more:
                return reach
            reach |= more

    def closure_of(self, val):
        """Corps de « let x: T = { … }() »."""
        if val and val[0] == "call" and val[1][0] == "clos":
            return val[1][2]
        return None

    def settings(self, sc):
        """Répartit les propriétés des contrôles : fixes, d'état fixe, ou d'état variable."""
        cls = sc.cls
        init = self.init_functions(cls)
        seen = {}                                   # (contrôle, propriété) → [(expr, au chargement)]

        def scan(body, alias, at_init):
            for n in walk(body):
                if not n:
                    continue
                hit = None
                if n[0] == "let" and len(n) == 5 and n[2] in sc.controls and n[2] not in alias:
                    alias = dict(alias, **{n[2]: n[2]})
                if n[0] == "assign" and n[2] == "=" and n[3][0] == "mem" and n[3][1]:
                    hit = (n[3][1], n[3][2], n[4])
                elif n[0] == "assign" and n[3][0] == "mem" and n[3][1]:
                    hit = (n[3][1], n[3][2], None)
                elif n[0] == "call" and n[1][0] == "mem" and n[1][1] and n[2]:
                    prop = {"setTitle": "text", "setOn": "isOn", "setValue": "value", "setProgress": "progress",
                            "setImage": "image"}.get(n[1][2])
                    if prop:
                        hit = (n[1][1], prop, n[2][0][1])
                    elif n[1][2] == "toggle" and n[1][1][0] == "mem":
                        hit = (n[1][1][1], n[1][1][2], None)
                if not hit or hit[0][0] != "id":
                    continue
                cname = alias.get(hit[0][1], hit[0][1])
                c = sc.controls.get(cname)
                if not c:
                    continue
                prop, val = hit[1], hit[2]
                if prop in CONST_PROPS:
                    self.fixed(c, prop, val)
                elif prop in STATE_PROPS:
                    seen.setdefault((cname, STATE_PROPS[prop]), []).append((val, at_init))

        for v in cls.vars.values():
            body = self.closure_of(v.val)
            if body and v.name in sc.controls:
                inner = next((n[2] for n in body if n[0] == "let" and control_type(n[3], n[4]) in KINDS), None)
                scan(body, {inner: v.name} if inner else {}, True)
        for f in cls.funcs.values():
            scan(f.body, {}, f.name in init)

        for (cname, prop), vals in seen.items():
            c = sc.controls[cname]
            fixed = simple_value(vals[0][0]) if len(vals) == 1 and vals[0][1] else None
            if fixed is not None:
                c.state[prop] = fixed
            else:
                c.slots[prop] = self.slot(f"{sc.name}.{cname}.{prop}")
        user = {"switch": "on", "slider": "value", "stepper": "value", "segments": "sel", "field": "text"}
        for n, c in enumerate(sc.controls.values(), 1):
            c.cid = sc.index * 100 + n
            prop = user.get(c.kind)
            if prop and prop not in c.slots:
                c.slots[prop] = self.slot(f"{sc.name}.{c.name}.{prop}")

    def fixed(self, c, prop, val):
        if prop == "image":
            v = image_ref(val)
        elif prop == "font":
            v = font_size(val)
        elif prop == "textColor":
            v = COLORS.get(val[2]) if val and val[0] == "mem" else None
        elif prop == "textAlignment":
            v = val[2] if val and val[0] == "mem" else None
        else:
            v = simple_value(val)
        if v is not None:
            c.const[prop] = v

    def collect_actions(self, sc):
        """addTarget, addAction(UIAction) et UIButton(primaryAction:)."""
        cls = sc.cls

        def closure_action(e):
            clos = next((n for n in walk(e) if n and n[0] == "clos"), None)
            return ("clos", clos[2]) if clos else None

        def scan(body, alias):
            for n in walk(body):
                if not n or n[0] != "call":
                    continue
                fn = callee(n)
                base = n[1][1] if n[1][0] == "mem" else None
                if fn in ("addTarget", "addAction") and base and base[0] == "id":
                    c = sc.controls.get(alias.get(base[1], base[1]))
                    if not c or not n[2]:
                        continue
                    event = arg(n, "for")
                    found = None
                    if fn == "addTarget":
                        sel = next((m for m in walk(n[2]) if m and m[0] == "sel"), None)
                        found = ("fn", sel[1]) if sel else None
                    else:
                        found = closure_action(n[2][0][1])
                    if found:
                        typing = event and event[0] == "mem" and event[2] == "editingChanged"
                        (c.changed if typing else c.actions).append(found)

        for v in cls.vars.values():
            if not v.val:
                continue
            body = self.closure_of(v.val)
            inner = next((n[2] for n in body if n[0] == "let" and control_type(n[3], n[4]) in KINDS), None) if body else None
            scan(v.val, {inner: v.name} if inner else {})
            pa = arg(v.val, "primaryAction") if v.val[0] == "call" else None
            if pa and v.name in sc.controls:
                found = closure_action(pa)
                if found:
                    sc.controls[v.name].actions.append(found)
        for f in cls.funcs.values():
            scan(f.body, {})

    def variables(self, sc):
        """Variables de la classe : constantes en ligne, tableaux constants, état."""
        cls = sc.cls
        sc.consts, sc.vars, sc.arrays = {}, {}, {}
        changed = {n[3][1] for f in cls.funcs.values() for n in walk(f.body)
                   if n and n[0] == "assign" and n[3][0] == "id"}
        mutated = {n[1][1][1] for f in cls.funcs.values() for n in walk(f.body)
                   if n and n[0] == "call" and n[1][0] == "mem" and n[1][1] and n[1][1][0] == "id"
                   and n[1][2] in ("append", "remove", "removeAll", "insert", "sort", "shuffle", "toggle", "removeLast")}
        for v in cls.vars.values():
            if v.name in sc.controls or control_type(v.typ, v.val) in KINDS:
                continue
            if v.val and v.val[0] == "arr":
                items = [simple_value(i) for i in v.val[1]]
                if items and v.name not in mutated and v.name not in changed and all(isinstance(i, str) for i in items):
                    sc.arrays[v.name] = items
                else:
                    self.notes.append((cls.path.name if cls.path else sc.name, v.line, f"var {v.name}", "seuls les tableaux constants de chaînes sont traduits"))
                continue
            val = simple_value(v.val)
            base = re.sub(r"[?!\s]", "", v.typ)
            t = {"Int": "int", "Bool": "bool", "String": "str", "Double": "flt", "Float": "flt",
                 "CGFloat": "flt", "TimeInterval": "flt"}.get(base)
            if t is None and not base:
                t = {bool: "bool", int: "int", float: "flt", str: "str"}.get(type(val))
            if t is None:
                if control_type(v.typ, v.val) not in CONTAINERS | UNSUPPORTED_VIEWS:
                    self.notes.append((cls.path.name if cls.path else sc.name, v.line, f"var {v.name}: {v.typ or '?'}", "type sans équivalent"))
                continue
            if val is not None and v.name not in changed and v.name not in mutated:
                sc.consts[v.name] = self.literal(t, val)
            else:
                sc.vars[v.name] = (t, self.slot(f"{sc.name}.{v.name}"), v.val)

    # ── valeurs ──
    def literal(self, t, v):
        if t == "str":
            return T(mstr(str(v)))
        if t == "bool":
            return B("1 != 0", "1 == 0") if v else B("1 == 0", "1 != 0")
        if t == "flt":
            return F(num(round(float(v) * 1000)))
        return I(num(int(v)))

    def load(self, t, slot):
        if t == "str":
            return T(f"<UIKitTexte***Lire>(win, {slot})")
        code = f"<DrvAPIInterCon***WinStateGet***>(win, {slot})"
        if t == "bool":
            return B(f"{code} != 0", f"{code} == 0")
        return E(t, code, "", "")

    def store(self, ctx, t, slot, e):
        if t == "str":
            ctx.put(f"let _: <i32> = <UIKitTexte***Ecrire>(win, {slot}, {self.as_str(ctx, e)});")
        else:
            ctx.put(f"let _: <i32> = <DrvAPIInterCon***WinStateSet***>(win, {slot}, {self.as_type(ctx, e, t)});")

    def as_type(self, ctx, e, t):
        """Code i32 (ou ptr pour str) de `e` converti vers `t`."""
        if t == "str":
            return self.as_str(ctx, e)
        if t == "bool":
            if e.t != "bool":
                raise SwiftError("booléen attendu")
            v = ctx.tmp("b")
            ctx.put(f"var {v}: <i32> = 0;")
            ctx.put(f"if ({e.c}) [ {v} = 1; ];")
            return v
        if e.t == t:
            return e.c
        if e.t == "int" and t == "flt":
            return f"({e.c} * 1000)"
        raise SwiftError(f"conversion {e.t} vers {t} non gérée")

    def as_str(self, ctx, e):
        if e.t == "str":
            return e.c
        if e.t == "int":
            return f"<DrvManSpec***IntToStr***>({e.c})"
        if e.t == "flt":
            return f"<UIKitTexte***Decimal>({e.c}, 0 - 1)"
        v = ctx.tmp("s")
        ctx.put(f'var {v}: <ptr> = "false";')
        ctx.put(f'if ({e.c}) [ {v} = "true"; ];')
        return v

    def atom(self, ctx, e, inside):
        """Condition utilisable dans un « && » ou un « || »."""
        if e.t != "bool":
            raise SwiftError("condition attendue")
        if e.k and e.k != inside:
            v = self.as_type(ctx, e, "bool")
            return B(f"{v} != 0", f"{v} == 0")
        return e

    def join(self, ctx, op, a, b):
        both = op == "&&"
        inside = "and" if both else "or"
        a, b = self.atom(ctx, a, inside), self.atom(ctx, b, inside)
        neg = "||" if both else "&&"
        return B(f"{a.c} {op} {b.c}", f"{a.n} {neg} {b.n}", inside)

    def negate(self, e):
        if e.t != "bool":
            raise SwiftError("condition attendue")
        return B(e.n, e.c, {"and": "or", "or": "and"}.get(e.k, ""))

    def control(self, ctx, e):
        if e and e[0] == "id":
            name = ctx.alias.get(e[1], e[1])
            if name not in ctx.locals:
                return ctx.sc.controls.get(name)
        return None

    def prop(self, ctx, c, prop):
        """Valeur courante d'une propriété d'état."""
        t = STATE_TYPES[prop]
        if prop in c.slots:
            v = self.load(t, c.slots[prop])
            if prop == "value" and c.kind in ("slider", "progress"):       # rangée en ‰ de la plage
                lo, hi = self.span(c)
                return F(f"({num(lo)} + (({v.c} * {num(hi - lo)}) / 1000))")
            return v
        return self.literal(t, c.state.get(prop, STATE_DEFAULTS[prop]))

    def span(self, c):
        lo = round(float(c.const.get("minimumValue", 0)) * 1000)
        hi = round(float(c.const.get("maximumValue", 100 if c.kind == "stepper" else 1)) * 1000)
        return lo, hi if hi > lo else lo + 1000

    # ── expressions ──
    def tr(self, ctx, e):
        k = e[0]
        if k in ("int", "flt", "bool"):
            return self.literal(k, e[1])
        if k == "str":
            out = None
            for p in e[1]:
                s = mstr(p) if isinstance(p, str) else self.as_str(ctx, self.tr(ctx, p))
                out = s if out is None else f"<DrvManSpec***StrConcat***>({out}, {s})"
            return T(out or '""')
        if k == "id":
            return self.tr_id(ctx, e[1])
        if k == "mem":
            return self.tr_mem(ctx, e)
        if k == "un":
            a = self.tr(ctx, e[2])
            if e[1] == "!":
                return self.negate(a)
            if e[1] == "-" and a.t in ("int", "flt"):
                return E(a.t, f"(0 - {a.c})", "", "")
        if k == "bin":
            return self.tr_bin(ctx, e)
        if k == "tern":
            c = self.tr(ctx, e[1])
            a, b = self.tr(ctx, e[2]), self.tr(ctx, e[3])
            t = "flt" if "flt" in (a.t, b.t) and a.t != b.t else a.t
            v = ctx.tmp("c")
            first = self.as_type(ctx, b, t)
            second = self.as_type(ctx, a, t)
            ctx.put(f"var {v}: <{'ptr' if t == 'str' else 'i32'}> = {first};")
            if c.t != "bool":
                raise SwiftError("condition attendue")
            ctx.put(f"if ({c.c}) [ {v} = {second}; ];")
            return B(f"{v} != 0", f"{v} == 0") if t == "bool" else E(t, v, "", "")
        if k == "call":
            return self.tr_call(ctx, e)
        if k == "idx" and e[1][0] == "id" and e[1][1] in ctx.sc.arrays:
            i = self.as_type(ctx, self.tr(ctx, e[2]), "int")
            return T(f"<{ctx.sc.module}***Liste_{e[1][1]}>({i})")
        raise SwiftError("expression sans équivalent")

    def tr_id(self, ctx, name):
        if name in ctx.locals:
            return ctx.locals[name]
        sc = ctx.sc
        if name in sc.consts:
            return sc.consts[name]
        if name in sc.vars:
            return self.load(*sc.vars[name][:2])
        raise SwiftError(f"« {name} » sans équivalent")

    def tr_mem(self, ctx, e):
        base, name = e[1], e[2]
        if base is None:
            raise SwiftError(f"« .{name} » sans équivalent")
        c = self.control(ctx, base)
        if c is None and base[0] == "mem" and base[2] == "titleLabel" and name == "text":
            c = self.control(ctx, base[1])
        if c is not None:
            if name in STATE_PROPS:
                return self.prop(ctx, c, STATE_PROPS[name])
            if name == "currentTitle":
                return self.prop(ctx, c, "text")
            raise SwiftError(f"propriété « {name} » non gérée")
        if base == ("id", "indexPath") and ctx.row is not None:
            if name in ("row", "item"):
                return I(ctx.row)
            if name == "section":
                return I("0")
        if base[0] == "id" and base[1] in ctx.sc.arrays:
            n = len(ctx.sc.arrays[base[1]])
            if name == "count":
                return I(str(n))
            if name == "isEmpty":
                return self.literal("bool", n == 0)
        b = self.tr(ctx, base)
        if b.t == "str" and name == "count":
            return I(f"<DrvManSpec***StrLen***>({b.c})")
        if b.t == "str" and name == "isEmpty":
            n = f"<DrvManSpec***StrLen***>({b.c})"
            return B(f"{n} == 0", f"{n} != 0")
        if name == "description":
            return T(self.as_str(ctx, b))
        raise SwiftError(f"propriété « {name} » sans équivalent")

    def tr_bin(self, ctx, e):
        op = e[1]
        if op == "??":
            a, dflt = self.tr(ctx, e[2]), simple_value(e[3])
            if (a.t == "str" and dflt == "") or (a.t in ("int", "flt") and dflt == 0) or (a.t == "bool" and dflt is False):
                return a                                    # valeur absente = vide / zéro côté Slura
            raise SwiftError("« ?? » n'est traduit que pour \"\", 0 et false")
        if op in ("&&", "||"):
            return self.join(ctx, op, self.tr(ctx, e[2]), self.tr(ctx, e[3]))
        if e[3] == ("nil",) or e[2] == ("nil",):
            raise SwiftError("comparaison à nil sans équivalent")
        a, b = self.tr(ctx, e[2]), self.tr(ctx, e[3])
        if op in ("==", "!=", "<", ">", "<=", ">=", "===", "!=="):
            opp = {"==": "!=", "!=": "==", "<": ">=", ">": "<=", "<=": ">", ">=": "<"}
            if op not in opp:
                raise SwiftError(f"« {op} » sans équivalent")
            if a.t == "str" and b.t == "str" and op in ("==", "!="):
                eq = f"<DrvManSpec***StrEqual***>({a.c}, {b.c})"
                r = B(f"{eq} != 0", f"{eq} == 0")
                return r if op == "==" else self.negate(r)
            if a.t == "bool" and b.t == "bool":
                a, b = I(self.as_type(ctx, a, "bool")), I(self.as_type(ctx, b, "bool"))
            t = "flt" if "flt" in (a.t, b.t) else "int"
            x, y = self.as_type(ctx, a, t), self.as_type(ctx, b, t)
            return B(f"{x} {op} {y}", f"{x} {opp[op]} {y}")
        return self.arith(ctx, op, a, b)

    def arith(self, ctx, op, a, b):
        if op == "+" and a.t == "str" and b.t == "str":
            return T(f"<DrvManSpec***StrConcat***>({a.c}, {b.c})")
        if a.t not in ("int", "flt") or b.t not in ("int", "flt"):
            raise SwiftError(f"opération « {op} » sans équivalent")
        t = "flt" if "flt" in (a.t, b.t) else "int"
        x, y = self.as_type(ctx, a, t), self.as_type(ctx, b, t)
        if op in "+-":
            return E(t, f"({x} {op} {y})", "", "")
        if t == "int":
            if op == "%":
                return I(f"({x} - (({x} / {y}) * {y}))")
            if op in "*/":
                return I(f"({x} {op} {y})")
        if op == "*":
            return F(f"(({x} * {y}) / 1000)")
        if op == "/":
            return F(f"(({x} * 1000) / {y})")
        raise SwiftError(f"opération « {op} » sans équivalent")

    def tr_call(self, ctx, e):
        fn, args, sc = callee(e), e[2], ctx.sc
        base = e[1][1] if e[1][0] == "mem" else None
        if base is None:
            if fn in ("Int", "Double", "Float", "CGFloat") and len(args) == 1:
                a = self.tr(ctx, args[0][1])
                if a.t == "str":
                    v = f"<DrvManSpec***StrToInt***>({a.c})"
                    if fn == "Int":
                        return I(v)
                    return F(f"<UIKitTexte***LireDecimal>({a.c})")
                if fn == "Int":
                    return a if a.t == "int" else I(f"({a.c} / 1000)")
                return F(self.as_type(ctx, a, "flt"))
            if fn == "String" and args:
                fmt = simple_value(arg(e, "format"))
                if fmt is not None:
                    return self.format(ctx, fmt, [v for (l, v) in args if l is None])
                return T(self.as_str(ctx, self.tr(ctx, args[0][1])))
            if fn in ("min", "max", "abs"):
                vals = [self.tr(ctx, v) for (_, v) in args]
                t = "flt" if any(v.t == "flt" for v in vals) else "int"
                codes = [self.as_type(ctx, v, t) for v in vals]
                if fn == "abs":
                    return E(t, f"<UIKitTexte***Absolu>({codes[0]})", "", "")
                out = codes[0]
                for c in codes[1:]:
                    out = f"<UIKitTexte***{'Min' if fn == 'min' else 'Max'}>({out}, {c})"
                return E(t, out, "", "")
            f = sc.cls.funcs.get(fn)
            if f:
                t = self.ret_type(f)
                if not t:
                    raise SwiftError(f"« {fn} » ne renvoie rien")
                return self.wrap(t, self.user_call(ctx, f, args))
        if base == ("mem", ("id", "UserDefaults"), "standard"):
            key = simple_value(arg(e, "forKey"))
            if key and fn in ("integer", "bool"):
                code = f"<DrvAPIInterCon***PrefGetInt***>({mstr(self.name + '.' + key)}, 0)"
                return I(code) if fn == "integer" else B(f"{code} != 0", f"{code} == 0")
            raise SwiftError("UserDefaults : seuls les entiers et booléens sont gérés")
        if fn == "trimmingCharacters" and base:
            return T(f"<DrvManSpec***StrTrim***>({self.as_str(ctx, self.tr(ctx, base))})")
        if fn == "hasPrefix" and base:
            code = f"<DrvManSpec***StrStartsWith***>({self.as_str(ctx, self.tr(ctx, base))}, {self.as_str(ctx, self.tr(ctx, args[0][1]))})"
            return B(f"{code} != 0", f"{code} == 0")
        raise SwiftError(f"appel « {fn or '?'} » sans équivalent")

    def format(self, ctx, fmt, args):
        out, pos, k = [], 0, 0
        for m in re.finditer(r"%(?:\.(\d))?(@|d|ld|i|f|lf|%)", fmt):
            if m.start() > pos:
                out.append(mstr(fmt[pos:m.start()]))
            pos = m.end()
            if m.group(2) == "%":
                out.append('"%"')
                continue
            if k >= len(args):
                raise SwiftError("String(format:) : argument manquant")
            v = self.tr(ctx, args[k])
            k += 1
            if m.group(2) in ("f", "lf"):
                dec = min(int(m.group(1)), 3) if m.group(1) else 3
                out.append(f"<UIKitTexte***Decimal>({self.as_type(ctx, v, 'flt')}, {dec})")
            else:
                out.append(self.as_str(ctx, v))
        if "%" in re.sub(r"%(?:\.\d)?(@|d|ld|i|f|lf|%)", "", fmt):
            raise SwiftError(f"format « {fmt} » non géré")
        if pos < len(fmt):
            out.append(mstr(fmt[pos:]))
        code = out[0] if out else '""'
        for s in out[1:]:
            code = f"<DrvManSpec***StrConcat***>({code}, {s})"
        return T(code)

    def wrap(self, t, code):
        return B(f"{code} != 0", f"{code} == 0") if t == "bool" else E(t, code, "", "")

    # ── fonctions de la classe ──
    TYPES = {"Int": "int", "Bool": "bool", "String": "str", "Double": "flt", "Float": "flt", "CGFloat": "flt"}

    def ret_type(self, f):
        return self.TYPES.get(f.ret, "")

    def fn_params(self, f):
        """Paramètres traduits ; les émetteurs (sender) disparaissent."""
        return [(label, name, self.TYPES[t]) for (label, name, t) in f.params if t in self.TYPES]

    def user_call(self, ctx, f, args):
        given = dict((l, v) for (l, v) in args if l)
        loose = [v for (l, v) in args if l is None]
        out = ["win"]
        for label, name, t in self.fn_params(f):
            v = loose.pop(0) if label == "_" and loose else given.get(label)
            if v is None:
                raise SwiftError(f"argument « {name} » manquant pour {f.name}")
            out.append(self.as_type(ctx, self.tr(ctx, v), t))
        return f"<{ctx.sc.module}***F_{f.name}>({', '.join(out)})"

    # ── instructions ──
    def run(self, ctx, body):
        for st in body:
            before, out = len(ctx.out), ctx.out
            ctx.line = st[1]
            try:
                self.stmt(ctx, st)
                self.done += 1
            except SwiftError as err:
                del out[before:]
                self.untranslated(ctx, st, str(err))

    def untranslated(self, ctx, st, why):
        path = ctx.path or ctx.sc.cls.path
        text = st[2] if st[0] == "unk" else ""
        if not text and path:
            lines = self.source(path)
            text = lines[st[1] - 1].strip() if 0 < st[1] <= len(lines) else st[0]
        ctx.put(f"/// NON TRADUIT (ligne {st[1]}) : {comment(text)}")
        self.note(ctx, st[1], text, why)

    _sources = {}

    def source(self, path):
        if path not in self._sources:
            self._sources[path] = path.read_text(encoding="utf-8", errors="replace").split("\n")
        return self._sources[path]

    def nested(self, ctx, body, binds=()):
        """Bloc indenté ; les variables locales du bloc n'en sortent pas."""
        saved = dict(ctx.locals), dict(ctx.alias), dict(ctx.alerts), dict(ctx.pushed)
        ctx.ind += 1
        for name, val in binds:
            ctx.locals[name] = val
        self.run(ctx, body)
        ctx.ind -= 1
        ctx.locals, ctx.alias, ctx.alerts, ctx.pushed = saved

    def conds(self, ctx, conds):
        """Conditions d'un if / guard : (condition ou None, liaisons « let x = … »)."""
        out, binds = None, []
        for c in conds:
            if c[0] == "bind":
                if c[1] == "self":
                    continue
                v = self.tr(ctx, c[2])
                if c[2][0] == "call" and callee(c[2]) in ("Int", "Double", "Float"):
                    src = self.tr(ctx, c[2][2][0][1])
                    if src.t == "str":                      # nombre lisible ?
                        ok = f"<UIKitTexte***EstNombre>({src.c})"
                        test = B(f"{ok} != 0", f"{ok} == 0")
                        out = test if out is None else self.join(ctx, "&&", out, test)
                name = ctx.tmp("l_")
                ctx.put(f"let {name}: <{'ptr' if v.t == 'str' else 'i32'}> = {self.as_type(ctx, v, v.t)};")
                val = self.wrap(v.t, name)
                binds.append((c[1], val))
                ctx.locals[c[1]] = val
                continue
            if c == ("id", "self"):
                continue
            v = self.tr(ctx, c)
            if v.t != "bool":
                raise SwiftError("condition attendue")
            out = v if out is None else self.join(ctx, "&&", out, v)
        return out, binds

    def stmt(self, ctx, st):
        k = st[0]
        if k == "unk":
            raise SwiftError(st[3])
        if k == "multi":
            for s in st[2]:
                self.stmt(ctx, s)
            return
        if k == "expr":
            return self.stmt_expr(ctx, st[2])
        if k == "let":
            return self.stmt_let(ctx, st)
        if k == "assign":
            return self.stmt_assign(ctx, st)
        if k in ("if", "guard"):
            saved = dict(ctx.locals)
            cond, binds = self.conds(ctx, st[2])
            if k == "if":
                ctx.locals = saved
                if cond is None:
                    cond = self.literal("bool", True)
                ctx.put(f"if ({cond.c}) [")
                self.nested(ctx, st[3], binds)
                if st[4]:
                    ctx.put("] else [")
                    self.nested(ctx, st[4])
                ctx.put("];")
            elif cond is not None:                          # les liaisons restent visibles après
                ctx.put(f"if ({cond.n}) [")
                self.nested(ctx, st[3])
                ctx.put("];")
            return
        if k == "ret":
            if st[2] is None or not ctx.ret:
                if st[2] is not None:
                    self.stmt_expr(ctx, st[2])
                ctx.put('ret "";' if ctx.ret == "str" else "ret 0;")
            else:
                ctx.put(f"ret {self.as_type(ctx, self.tr(ctx, st[2]), ctx.ret)};")
            return
        if k == "while":
            go = ctx.tmp("go")
            ctx.put(f"var {go}: <i32> = 1;")
            ctx.put(f"loop ({go} != 0) [")
            ctx.ind += 1
            cond, _ = self.conds(ctx, st[2])
            cond = cond or self.literal("bool", True)
            ctx.put(f"if ({cond.n}) [ {go} = 0; ];")
            ctx.put(f"if ({go} != 0) [")
            self.nested(ctx, st[3])
            ctx.put("];")
            ctx.ind -= 1
            ctx.put("];")
            return
        if k == "for":
            return self.stmt_for(ctx, st)
        if k == "switch":
            return self.stmt_switch(ctx, st)
        raise SwiftError(f"« {k} » sans équivalent")

    def stmt_let(self, ctx, st):
        _, _, name, typ, val = st
        sc = ctx.sc
        kind = control_type(typ, val)
        if kind in KINDS or kind in CONTAINERS:
            return                                          # contrôle : déjà recensé
        if val is None:
            t = self.TYPES.get(re.sub(r"[?!\s]", "", typ))
            if not t:
                raise SwiftError(f"variable « {name} » sans valeur")
            val = {"int": ("int", 0), "flt": ("flt", 0.0), "bool": ("bool", False), "str": ("str", [])}[t]
        if val[0] == "call":
            fn = callee(val)
            if fn == "UIAlertController":
                ctx.alerts[name] = {"title": arg(val, "title"), "message": arg(val, "message"), "actions": []}
                return
            if fn == "UIAlertAction":
                ctx.alerts[name] = val
                return
            if fn in self.screens:
                ctx.pushed[name] = fn
                return
            if fn == "instantiateViewController":
                ident = simple_value(arg(val, "withIdentifier"))
                hit = re.search(r"\w+", typ).group(0) if typ else ident
                if hit in self.screens:
                    ctx.pushed[name] = hit
                    return
            if fn == "dequeueReusableCell" or fn == "UITableViewCell":
                return
        v = self.tr(ctx, val)
        want = self.TYPES.get(re.sub(r"[?!\s]", "", typ), v.t)
        code = self.as_type(ctx, v, want)
        local = f"v_{name}_{ctx.tmp('')}"
        ctx.put(f"var {local}: <{'ptr' if want == 'str' else 'i32'}> = {code};")
        ctx.locals[name] = self.wrap(want, local)
        ctx.locals["\0" + name] = local                     # nom Maratine, pour l'affectation

    def stmt_assign(self, ctx, st):
        _, _, op, left, right = st
        sc = ctx.sc
        if left[0] == "mem" and left[2] in STYLE_PROPS:
            return
        if left[0] == "id" and left[1] in STYLE_PROPS | {"title"}:
            if left[1] == "title":
                sc.title = simple_value(right) or sc.title
            return
        if left == ("mem", ("id", "navigationItem"), "title"):
            sc.title = simple_value(right) or sc.title
            return
        if left == ("mem", ("mem", ("id", "UIPasteboard"), "general"), "string"):
            ctx.put(f"let _: <i32> = <DrvAPIInterCon***ClipboardSetText***>({self.as_str(ctx, self.tr(ctx, right))});")
            return
        if left == ("id", "_"):
            return self.stmt_expr(ctx, right)
        if left[0] == "mem" and left[1]:
            c = self.control(ctx, left[1])
            if c is not None and left[2] in CONST_PROPS:
                return
            if c is not None and left[2] in STATE_PROPS:
                prop = STATE_PROPS[left[2]]
                if prop not in c.slots:
                    return                                  # valeur fixe, déjà dans l'écran
                v = self.tr(ctx, right)
                if op != "=":
                    v = self.arith(ctx, op[0], self.prop(ctx, c, prop), v)
                return self.set_prop(ctx, c, prop, v)
        if left[0] != "id":
            raise SwiftError("affectation sans équivalent")
        name = left[1]
        v = self.tr(ctx, right)
        if op != "=":
            v = self.arith(ctx, op[0], self.tr_id(ctx, name), v)
        if "\0" + name in ctx.locals:
            t = ctx.locals[name].t
            ctx.put(f"{ctx.locals[chr(0) + name]} = {self.as_type(ctx, v, t)};")
        elif name in sc.vars:
            self.store(ctx, sc.vars[name][0], sc.vars[name][1], v)
        else:
            raise SwiftError(f"« {name} » sans équivalent")

    def set_prop(self, ctx, c, prop, v):
        if prop == "value" and c.kind in ("slider", "progress"):
            lo, hi = self.span(c)
            code = f"((({self.as_type(ctx, v, 'flt')} - {num(lo)}) * 1000) / {num(hi - lo)})"
            v = F(f"<UIKitTexte***Borne>({code}, 0, 1000)")
        self.store(ctx, STATE_TYPES[prop], c.slots[prop], v)

    def stmt_for(self, ctx, st):
        _, _, name, seq, body = st
        i = ctx.tmp("i")
        if any(n and n[0] in ("break", "continue") for n in walk(body)):
            raise SwiftError("break / continue non gérés")
        if seq[0] == "bin" and seq[1] in ("...", "..<"):
            a = self.as_type(ctx, self.tr(ctx, seq[2]), "int")
            b = self.as_type(ctx, self.tr(ctx, seq[3]), "int")
            val = I(i)
            end = ctx.tmp("n")
            ctx.put(f"let {end}: <i32> = {b};")
            test = f"{i} {'<=' if seq[1] == '...' else '<'} {end}"
        elif seq[0] == "id" and seq[1] in ctx.sc.arrays:
            a, val = "0", T(f"<{ctx.sc.module}***Liste_{seq[1]}>({i})")
            test = f"{i} < {len(ctx.sc.arrays[seq[1]])}"
        else:
            if all(callee(n) in LAYOUT_CALLS for n in walk(body) if n and n[0] == "call"):
                return                                      # boucle de mise en page
            raise SwiftError("séquence de boucle non gérée")
        ctx.put(f"var {i}: <i32> = {a};")
        ctx.put(f"loop ({test}) [")
        self.nested(ctx, body, [] if name == "_" else [(name, val)])
        ctx.put(f"    {i} = {i} + 1;")
        ctx.put("];")

    def stmt_switch(self, ctx, st):
        _, _, subject, cases = st
        v = self.tr(ctx, subject)
        if v.t not in ("int", "str"):
            raise SwiftError("switch : seuls Int et String sont gérés")
        s, hit = ctx.tmp("s"), ctx.tmp("ok")
        ctx.put(f"let {s}: <{'ptr' if v.t == 'str' else 'i32'}> = {v.c};")
        ctx.put(f"var {hit}: <i32> = 0;")
        for pats, body in cases:
            body = [b for b in body if b[0] != "break"]
            if pats is None:
                ctx.put(f"if ({hit} == 0) [")
            else:
                tests = []
                for p in pats:
                    if p[0] == "bin" and p[1] in ("...", "..<") and v.t == "int":
                        lo = self.as_type(ctx, self.tr(ctx, p[2]), "int")
                        hi = self.as_type(ctx, self.tr(ctx, p[3]), "int")
                        tests.append(f"{s} >= {lo} && {s} {'<=' if p[1] == '...' else '<'} {hi}")
                    elif v.t == "str":
                        tests.append(f"<DrvManSpec***StrEqual***>({s}, {self.as_str(ctx, self.tr(ctx, p))}) != 0")
                    else:
                        tests.append(f"{s} == {self.as_type(ctx, self.tr(ctx, p), 'int')}")
                m = ctx.tmp("m")
                ctx.put(f"var {m}: <i32> = 0;")
                for t in tests:
                    ctx.put(f"if ({t}) [ {m} = 1; ];")
                ctx.put(f"if ({hit} == 0 && {m} != 0) [")
                ctx.put(f"    {hit} = 1;")
            self.nested(ctx, body)
            ctx.put("];")

    def go(self, ctx, name):
        if name not in self.screens:
            raise SwiftError(f"écran « {name} » introuvable")
        ctx.put(f"let _: <i32> = <DrvAPIInterCon***WinStateSet***>(win, {S_BACK}, {ctx.sc.index});")
        ctx.put(f"let _: <i32> = <DrvAPIInterCon***WinStateSet***>(win, {S_SCREEN}, {self.screens[name].index});")

    def target_screen(self, ctx, e):
        if e and e[0] == "id":
            return ctx.pushed.get(e[1])
        if e and e[0] == "call" and callee(e) in self.screens:
            return callee(e)
        return None

    def stmt_expr(self, ctx, e):
        if e[0] != "call":
            raise SwiftError("instruction sans effet")
        fn, args, sc = callee(e), e[2], ctx.sc
        base = e[1][1] if e[1][0] == "mem" else None
        clos = next((v for (_, v) in args if v[0] == "clos"), None)
        if base == ("id", "super") or fn in LAYOUT_CALLS:
            return
        if fn == "forEach" and clos and all(callee(n) in LAYOUT_CALLS for n in walk(clos[2]) if n and n[0] == "call"):
            return
        c = self.control(ctx, base) if base else None
        if c is not None:
            if fn in ("addTarget", "addAction", "setImage"):
                return
            prop = {"setTitle": "text", "setOn": "on", "setValue": "value", "setProgress": "value"}.get(fn)
            if prop:
                if prop in c.slots:
                    self.set_prop(ctx, c, prop, self.tr(ctx, args[0][1]))
                return
            if fn in ("becomeFirstResponder", "resignFirstResponder"):
                ctx.put(f"let _: <i32> = <DrvAPIInterCon***WinStateSet***>(win, {S_FOCUS}, {c.cid if fn[0] == 'b' else 0});")
                return
        if fn == "endEditing":
            ctx.put(f"let _: <i32> = <DrvAPIInterCon***WinStateSet***>(win, {S_FOCUS}, 0);")
            return
        if fn == "toggle" and base:
            if base[0] == "mem" and base[1] and self.control(ctx, base[1]) and base[2] in STATE_PROPS:
                t = self.control(ctx, base[1])
                return self.set_prop(ctx, t, STATE_PROPS[base[2]], self.negate(self.tr(ctx, base)))
            return self.stmt_assign(ctx, ("assign", ctx.line, "=", base, ("un", "!", base)))
        if fn in ("print", "NSLog", "debugPrint") and base is None:
            text = self.as_str(ctx, self.tr(ctx, args[0][1])) if args else '""'
            ctx.put(f"let _: <i32> = <DrvAPIInterCon***SerialLog***>({text});")
            return
        if fn in ("pushViewController", "present", "show") and args:
            first = args[0][1]
            if first[0] == "id" and isinstance(ctx.alerts.get(first[1]), dict):
                return self.present_alert(ctx, ctx.alerts[first[1]])
            return self.go(ctx, self.target_screen(ctx, first) or "?")
        if fn == "performSegue":
            return self.go(ctx, sc.segues.get(simple_value(arg(e, "withIdentifier"))) or "?")
        if fn in ("dismiss", "popViewController", "popToRootViewController"):
            back = f"<DrvAPIInterCon***WinStateGet***>(win, {S_BACK})"
            ctx.put(f"let _: <i32> = <DrvAPIInterCon***WinStateSet***>(win, {S_SCREEN}, {'0' if 'Root' in fn else back});")
            if clos:
                self.run(ctx, clos[2])
            return
        if fn == "addAction" and base and base[0] == "id" and isinstance(ctx.alerts.get(base[1]), dict):
            act = args[0][1]
            if act[0] == "id" and act[1] in ctx.alerts:
                act = ctx.alerts[act[1]]
            ctx.alerts[base[1]]["actions"].append(act)
            return
        if fn == "set" and base == ("mem", ("id", "UserDefaults"), "standard"):
            key, v = simple_value(arg(e, "forKey")), self.tr(ctx, args[0][1])
            if not key or v.t not in ("int", "bool"):
                raise SwiftError("UserDefaults : seuls les entiers et booléens sont gérés")
            ctx.put(f"let _: <i32> = <DrvAPIInterCon***PrefSetInt***>({mstr(self.name + '.' + key)}, {self.as_type(ctx, v, v.t)});")
            return
        if fn == "synchronize":
            return
        if fn == "animate" and base == ("id", "UIView") and clos:
            return self.run(ctx, clos[2])                   # état final, sans l'animation
        if fn == "async" and base == ("mem", ("id", "DispatchQueue"), "main") and clos:
            return self.run(ctx, clos[2])
        if base is None and fn in sc.cls.funcs:
            t = self.ret_type(sc.cls.funcs[fn])
            ctx.put(f"let _: <{'ptr' if t == 'str' else 'i32'}> = {self.user_call(ctx, sc.cls.funcs[fn], args)};")
            return
        raise SwiftError(f"appel « {fn or '?'} » sans équivalent")

    def present_alert(self, ctx, alert):
        ok = cancel = None
        for act in alert["actions"]:
            style = arg(act, "style")
            title = simple_value(arg(act, "title"))
            clos = next((v for (_, v) in act[2] if v[0] == "clos"), None)
            entry = (title or "OK", clos[2] if clos else [])
            if style and style[0] == "mem" and style[2] == "cancel" and cancel is None:
                cancel = entry
            elif ok is None:
                ok = entry
            else:
                self.note(ctx, ctx.line, title or "", "alerte : deux boutons au plus")
        if ok is None and cancel is not None:
            ok, cancel = cancel, None
        ok = ok or ("OK", [])
        self.alerts.append((ctx.sc, ok, cancel, ctx.path))
        for slot, key in ((S_ALERT_T, "title"), (S_ALERT_M, "message")):
            e = alert[key]
            text = '""' if e is None or e == ("nil",) else self.as_str(ctx, self.tr(ctx, e))
            ctx.put(f"let _: <i32> = <UIKitTexte***Ecrire>(win, {slot}, {text});")
        ctx.put(f"let _: <i32> = <DrvAPIInterCon***WinStateSet***>(win, {S_ALERT}, {len(self.alerts)});")

    # ── génération d'un écran ──
    def actions(self, ctx, acts):
        for kind, what in acts:
            if kind == "go":
                self.go(ctx, what)
            elif kind == "clos":
                self.run(ctx, what)
            elif what in ctx.sc.cls.funcs:
                f = ctx.sc.cls.funcs[what]
                if self.fn_params(f):
                    self.note(ctx, f.line, what, "action avec paramètres non gérée")
                    continue
                t = self.ret_type(f)
                ctx.put(f"let _: <{'ptr' if t == 'str' else 'i32'}> = <{ctx.sc.module}***F_{what}>(win);")
            else:
                self.note(ctx, 0, what, "action introuvable dans le code Swift")

    def screen_module(self, sc):
        head = [
            f"// {sc.module} — écran {sc.name}, généré depuis UIKit par generate_mara_from_uikit.py.",
            "// Sans état : tout vit dans WinState (fenêtre `win`).",
            "",
            "#base <std***ComTpe***SlulFrmt***[ DrvAPIInterCon, DrvManSpec ]>;",
            "#base <MaratineKit>;",
            "",
        ]
        cls, body = sc.cls, []
        for name, items in sc.arrays.items():
            body.append(f"rel op Liste_{name}: [i i32] [")
            body += [f"    if (i == {k}) [ ret {mstr(s)}; ];" for k, s in enumerate(items)]
            body += ['    ret "";', "];", ""]

        called = {n[1] for f in cls.funcs.values() for n in walk(f.body) if n and n[0] == "sel"}
        for f in cls.funcs.values():
            if f.name in IGNORED_FUNCS or f.name in INIT_ROOTS or f.name in APPEAR_ROOTS:
                continue
            ctx = Ctx(self, sc, path=f.path)
            ctx.ret = self.ret_type(f)
            params = ["win i32"]
            for _, pname, t in self.fn_params(f):
                params.append(f"p_{pname} {'ptr' if t == 'str' else 'i32'}")
                ctx.locals[pname] = self.wrap(t, f"p_{pname}")
            if f.name == "tableView_didSelectRowAt":
                params.append("ligne i32")
                ctx.row = "ligne"
            # sender : le contrôle qui déclenche l'action, s'il est unique
            sender = next((p for p in f.params if p[2] in KINDS), None)
            if sender:
                owners = [c.name for c in sc.controls.values() if ("fn", f.name) in c.actions + c.changed]
                if len(owners) == 1:
                    ctx.alias[sender[1]] = owners[0]
            unknown = [p for p in f.params if p[2] not in self.TYPES and p[2] not in KINDS
                       and p[2] not in ("Any", "AnyObject", "IndexPath", "UIControl", "UIBarButtonItem", "UIView")]
            if unknown and f.name not in called:
                self.note(ctx, f.line, f"func {f.name}", f"paramètre {unknown[0][2]} sans équivalent")
            self.run(ctx, f.body)
            body.append(f"rel op F_{f.name}: [{', '.join(params)}] [")
            body += ctx.out
            body += ['    ret "";' if ctx.ret == "str" else "    ret 0;", "];", ""]

        # Chargement : valeurs de départ, réglages des contrôles, puis viewDidLoad.
        ctx = Ctx(self, sc)
        for name, (t, slot, val) in sc.vars.items():
            if val is not None:
                ctx.line = cls.vars[name].line
                try:
                    self.store(ctx, t, slot, self.tr(ctx, val))
                except SwiftError as err:
                    self.note(ctx, ctx.line, f"var {name}", str(err))
        for c in sc.controls.values():
            for prop, slot in c.slots.items():
                v = c.state.get(prop, STATE_DEFAULTS[prop])
                if v != 0 and v != "":
                    self.set_prop(ctx, c, prop, self.literal(STATE_TYPES[prop], v))
        for v in cls.vars.values():
            clos = self.closure_of(v.val)
            if clos and v.name in sc.controls:
                sub = Ctx(self, sc)
                inner = next((n[2] for n in clos if n[0] == "let" and control_type(n[3], n[4]) in KINDS), None)
                if inner:
                    sub.alias[inner] = v.name
                self.run(sub, [s for s in clos if s[0] != "ret"])
                ctx.out += sub.out
        for root in INIT_ROOTS:
            if root in cls.funcs:
                ctx.path = cls.funcs[root].path
                self.run(ctx, cls.funcs[root].body)
        body += ["/// Chargement de l'écran (viewDidLoad), une fois par fenêtre.", "rel op Charger: [win i32] ["]
        body += ctx.out + ["    ret 0;", "];", ""]

        ctx = Ctx(self, sc)
        for root in APPEAR_ROOTS:
            if root in cls.funcs:
                ctx.path = cls.funcs[root].path
                self.run(ctx, cls.funcs[root].body)
        body += ["/// Écran affiché (viewWillAppear, viewDidAppear).", "rel op Afficher: [win i32] ["]
        body += ctx.out + ["    ret 0;", "];", ""]

        ctx = Ctx(self, sc)
        ctx.put("let enc: <i32> = <DrvAPIInterCon***MgcEncoderCurrent***()>;")
        ctx.put("let kU: <i32> = <MaratineKit***ShiUI***Frame***KU>(kX, kY);")
        ctx.put("var y: <i32> = haut;")
        for name in sc.order:
            self.draw(ctx, sc.controls[name])
        ctx.put("ret y;")
        body += [
            "/// Dessin et gestes. Rend le bas du contenu (cotes design).",
            "rel op Dessiner: [win i32, x i32, haut i32, w i32, kX i32, kY i32, fnt ptr, mx i32, my i32, btn i32, click i32, kc i32, tick i32] [",
        ]
        body += ctx.out + ["];", "", "rel op Destroy: [] [ ret 0; ];", ""]
        return "\n".join(head + body)

    # ── dessin d'un contrôle ──
    def draw(self, ctx, c):
        W, C, FR, TH = ("MaratineKit***ShiUI***Widget", "MaratineKit***ShiUI***Controls",
                        "MaratineKit***ShiUI***Frame", "MaratineKit***ShiUI***Theme")
        X, Y = f"<{FR}***X>(0, kX, x)", f"<{FR}***Y>(0, kY, y)"
        PW = f"<{FR}***S>(kX, w)"
        ctx.put(f"/// {c.name}")
        hidden = "hidden" in c.slots
        if not hidden and c.state.get("hidden"):
            return
        if hidden:
            ctx.put(f"if ({self.prop(ctx, c, 'hidden').n}) [")
            ctx.ind += 1
        off = "0"
        if "enabled" in c.slots:
            off = self.as_type(ctx, self.negate(self.prop(ctx, c, "enabled")), "bool")
        elif c.state.get("enabled") is False:
            off = "1"

        def when(test, acts, before=()):
            """Bloc d'actions déclenché par `test`."""
            if not acts and not before:
                return
            ctx.put(f"if ({test}) [")
            ctx.ind += 1
            for line in before:
                ctx.put(line)
            saved = dict(ctx.locals)
            self.actions(ctx, acts)
            ctx.locals = saved
            ctx.ind -= 1
            ctx.put("];")

        def setslot(prop, code):
            return f"let _: <i32> = <DrvAPIInterCon***WinStateSet***>(win, {c.slots[prop]}, {code});"

        if c.kind == "label":
            text = self.prop(ctx, c, "text").c
            size = max(12, min(48, int(c.const.get("font", 18))))
            color = f"0xFF{c.const['textColor']}" if c.const.get("textColor") else f"<{TH}***OnBg>()"
            align = {"center": 1, "right": 2}.get(c.const.get("textAlignment"), 0)
            if c.const.get("numberOfLines", 1) == 1:
                ctx.put(f"let _: <i32> = <{W}***Label>(0, 0, kX, kY, x, y, w, {text}, {color}, {size}, {align}, fnt);")
                ctx.put(f"y = y + {size + 22};")
            else:
                h = ctx.tmp("h")
                ctx.put(f"let {h}: <i32> = <{W}***Para>(0, 0, kX, kY, x, y, w, {text}, {color}, {size}, fnt);")
                ctx.put(f"y = y + (({h} * 1000) / kY) + 16;")

        elif c.kind == "button":
            over = ctx.tmp("o")
            img = c.const.get("image")
            icon = mstr(SF_ICONS[self.sf(img)]) if img and img[0] == "sf" and self.sf(img) in SF_ICONS else "nullptr"
            ctx.put(f"let {over}: <i32> = <{C}***Button>({X}, {Y}, {PW}, <{FR}***S>(kY, 50), {self.prop(ctx, c, 'text').c}, 1, {icon}, {off}, fnt, kU, mx, my, btn);")
            when(f"{over} != 0 && click != 0", c.actions)
            ctx.put("y = y + 62;")

        elif c.kind == "field":
            over, focus = ctx.tmp("o"), ctx.tmp("f")
            fslot = f"<DrvAPIInterCon***WinStateGet***>(win, {S_FOCUS})"
            text = self.prop(ctx, c, "text").c
            if c.const.get("isSecureTextEntry"):
                text = f"<UIKitTexte***Masque>({text})"
            hint = mstr(c.const.get("placeholder", ""))
            ctx.put(f"var {focus}: <i32> = 0;")
            ctx.put(f"if ({fslot} == {c.cid}) [ {focus} = 1; ];")
            ctx.put(f"let {over}: <i32> = <{C}***Field>({X}, {Y}, {PW}, <{FR}***S>(kY, 50), {text}, {hint}, nullptr, {focus}, {off}, fnt, kU, tick, mx, my);")
            ctx.put(f"if (click != 0 && {over} != 0) [ let _: <i32> = <DrvAPIInterCon***WinStateSet***>(win, {S_FOCUS}, {c.cid}); ];")
            ctx.put(f"if (click != 0 && {over} == 0 && {focus} != 0) [ let _: <i32> = <DrvAPIInterCon***WinStateSet***>(win, {S_FOCUS}, 0); ];")
            key = ctx.tmp("k")
            ctx.put(f"var {key}: <i32> = 0;")
            ctx.put(f"if ({focus} != 0 && kc != 0) [ {key} = <UIKitTexte***Touche>(win, {c.slots['text']}, kc); ];")
            when(f"{key} == 1", c.changed)
            acts = list(c.actions)
            if "textFieldShouldReturn" in ctx.sc.cls.funcs:
                acts.append(("fn", "textFieldShouldReturn"))
            when(f"{key} == 2", acts, [f"let _: <i32> = <DrvAPIInterCon***WinStateSet***>(win, {S_FOCUS}, 0);"])
            ctx.put("y = y + 62;")

        elif c.kind == "switch":
            on = self.as_type(ctx, self.prop(ctx, c, "on"), "bool")
            hit = ctx.tmp("o")
            ctx.put(f"let _: <i32> = <{W}***Row>(0, 0, kX, kY, x, y, w, nullptr, {mstr(c.label())}, nullptr, 47, fnt);")
            ctx.put(f"let {hit}: <i32> = <{W}***Toggle>(0, 0, kX, kY, x, y, w, {on}, {off}, mx, my, click);")
            when(f"{hit} != 0", c.actions, [setslot("on", f"1 - {on}")])
            ctx.put("y = y + 56;")

        elif c.kind == "slider":
            v, now = ctx.tmp("v"), ctx.tmp("p")
            ctx.put(f"let _: <i32> = <{W}***Label>(0, 0, kX, kY, x, y, w, {mstr(c.label())}, <{TH}***OnBgStatus>(), 14, 0, fnt);")
            ctx.put("y = y + 26;")
            ctx.put(f"let {now}: <i32> = {self.load('flt', c.slots['value']).c};")
            ctx.put(f"let {v}: <i32> = <{C}***Slider>({X}, {Y}, {PW}, {now}, kU, mx, my);")
            when(f"{v} >= 0 && {v} != {now} && (btn & 1) != 0 && {off} == 0", c.actions, [setslot("value", v)])
            ctx.put("y = y + 42;")

        elif c.kind == "stepper":
            lo, hi = self.span(c)
            step = round(float(c.const.get("stepValue", 1)) * 1000)
            now, d, n = ctx.tmp("p"), ctx.tmp("d"), ctx.tmp("n")
            ctx.put(f"let {now}: <i32> = {self.load('flt', c.slots['value']).c};")
            ctx.put(f"let _: <i32> = <{W}***Row>(0, 0, kX, kY, x, y, w, nullptr, {mstr(c.label())}, nullptr, 152, fnt);")
            ctx.put(f"let {d}: <i32> = <{W}***Stepper>(0, 0, kX, kY, x, y, w, <UIKitTexte***Decimal>({now}, 0 - 1), fnt, mx, my, click);")
            ctx.put(f"let {n}: <i32> = <UIKitTexte***Borne>(({now} + ({d} * {step})), {num(lo)}, {num(hi)});")
            when(f"{n} != {now} && {off} == 0", c.actions, [setslot("value", n)])
            ctx.put("y = y + 62;")

        elif c.kind == "segments":
            items = c.const.get("items") or []
            sel, h = ctx.tmp("p"), ctx.tmp("o")
            if not items:
                self.note(ctx, 0, c.name, "segments sans titre")
            elif len(items) == 2:
                ctx.put(f"let {sel}: <i32> = {self.load('int', c.slots['sel']).c};")
                ctx.put(f"let {h}: <i32> = <{C}***Segmented>({X}, {Y}, {PW}, <{FR}***S>(kY, 50), {mstr(items[0])}, {mstr(items[1])}, ({sel} + 1), fnt, kU, mx, my);")
                when(f"click != 0 && {h} != 0 && {h} != ({sel} + 1) && {off} == 0", c.actions, [setslot("sel", f"{h} - 1")])
            else:
                bw = ctx.tmp("l")
                ctx.put(f"let {sel}: <i32> = {self.load('int', c.slots['sel']).c};")
                ctx.put(f"let {bw}: <i32> = (w - {8 * (len(items) - 1)}) / {len(items)};")
                for k, title in enumerate(items):
                    st, h = ctx.tmp("s"), ctx.tmp("o")
                    ctx.put(f"var {st}: <i32> = 0;")
                    ctx.put(f"if ({sel} == {k}) [ {st} = 1; ];")
                    ctx.put(f"let {h}: <i32> = <{W}***Btn>(0, 0, kX, kY, (x + ({k} * ({bw} + 8))), y, {bw}, {mstr(title)}, {st}, fnt, mx, my, btn, click);")
                    when(f"{h} != 0 && {st} == 0 && {off} == 0", c.actions, [setslot("sel", str(k))])
            ctx.put("y = y + 62;")

        elif c.kind == "progress":
            lo, hi = self.span(c)
            if "value" in c.slots:
                v = self.load("flt", c.slots["value"]).c
            else:
                v = num(round((float(c.state.get("value", 0)) * 1000 - lo) * 1000 / (hi - lo)))
            ctx.put(f"let _: <i32> = <{W}***Progress>(0, 0, kX, kY, x, (y + 8), w, {v});")
            ctx.put("y = y + 32;")

        elif c.kind == "image":
            self.draw_image(ctx, c, FR)

        elif c.kind == "table":
            self.draw_table(ctx, W, FR)

        if hidden:
            ctx.ind -= 1
            ctx.put("];")

    @staticmethod
    def sf(img):
        return re.sub(r"\.(fill|circle\.fill)$", "", img[1])

    def draw_image(self, ctx, c, FR):
        img = c.const.get("image")
        if not img:
            return self.note(ctx, 0, c.name, "image posée par le code : aucune image fixe trouvée")
        side = 160
        if img[0] == "sf":
            if self.sf(img) not in SF_ICONS:
                return self.note(ctx, 0, c.name, f"symbole « {img[1]} » absent des icônes ShiUI")
            path, side = f'<MaratineKit***ShiUI***Theme***IconPath>({mstr(SF_ICONS[self.sf(img)])}, 0)', 48
        elif img[1] in self.assets:
            self.used_assets.add(img[1])
            path = mstr(f"SDC:/apps/{self.name}/{self.name}.slasset/{asset_file(img[1])}")
        else:
            return self.note(ctx, 0, c.name, f"image « {img[1]} » introuvable dans les .xcassets (PNG)")
        im, iw, ih = ctx.tmp("im"), ctx.tmp("iw"), ctx.tmp("ih")
        ctx.put(f"let {im}: <i32> = <DrvAPIInterCon***ImageLoad***>({path});")
        ctx.put(f"if ({im} != 0) [")
        ctx.put(f"    let {ih}: <i32> = <{FR}***S>(kU, {side});")
        ctx.put(f"    let {iw}: <i32> = ({ih} * <DrvAPIInterCon***ImageGetWidth***>({im})) / <DrvAPIInterCon***ImageGetHeight***>({im});")
        ctx.put(f"    let _: <i32> = <DrvAPIInterCon***MgcEncImageDraw***>(enc, {im}, <{FR}***X>(0, kX, x), <{FR}***Y>(0, kY, y), {iw}, {ih});")
        ctx.put("];")
        ctx.put(f"y = y + {side + 16};")

    def draw_table(self, ctx, W, FR):
        funcs = ctx.sc.cls.funcs
        rows, cell = funcs.get("tableView_numberOfRowsInSection"), funcs.get("tableView_cellForRowAt")
        if not rows or not cell:
            return self.note(ctx, 0, "UITableView", "numberOfRowsInSection ou cellForRowAt introuvable")
        ret = next((s for s in rows.body if s[0] == "ret" and s[2]), None)
        texts = {}
        for s in walk(cell.body):
            if s and s[0] == "assign" and s[3][0] == "mem":
                left = s[3]
                if left[2] == "text" and left[1] and left[1][0] == "mem" and left[1][2] in ("textLabel", "detailTextLabel"):
                    texts["main" if left[1][2] == "textLabel" else "sub"] = s[4]
                elif left[2] == "text" and left[1] and left[1][0] == "id":
                    texts.setdefault("main", s[4])
                elif left[2] == "secondaryText":
                    texts["sub"] = s[4]
        if not ret or "main" not in texts:
            return self.note(ctx, cell.line, "cellForRowAt", "texte des cellules non trouvé")
        i, n = ctx.tmp("i"), ctx.tmp("n")
        before = len(ctx.out)
        try:
            ctx.put(f"let {n}: <i32> = {self.as_type(ctx, self.tr(ctx, ret[2]), 'int')};")
            ctx.put(f"var {i}: <i32> = 0;")
            ctx.put(f"loop ({i} < {n}) [")
            ctx.ind += 1
            ctx.row = i
            main = self.as_str(ctx, self.tr(ctx, texts["main"]))
            sub = self.as_str(ctx, self.tr(ctx, texts["sub"])) if "sub" in texts else "nullptr"
            ctx.put(f"let _: <i32> = <{W}***Row>(0, 0, kX, kY, x, y, w, nullptr, {main}, {sub}, 0, fnt);")
            if "tableView_didSelectRowAt" in funcs:
                ctx.put(f"if (click != 0 && <{FR}***Hit>(0, 0, kX, kY, x, y, w, 48, mx, my) != 0) [ let _: <i32> = <{ctx.sc.module}***F_tableView_didSelectRowAt>(win, {i}); ];")
            ctx.put("y = y + 56;")
            ctx.put(f"{i} = {i} + 1;")
            ctx.ind -= 1
            ctx.put("];")
        except SwiftError as err:
            ctx.ind = 1
            del ctx.out[before:]
            self.note(ctx, cell.line, "cellForRowAt", str(err))
        ctx.row = None

    # ── module principal ──
    def main_module(self, first):
        screens = list(self.screens.values())
        n = len(screens)
        L = [
            f"// {self.name} — généré depuis un projet UIKit par generate_mara_from_uikit.py.",
            f"// WinState : {S_BTN} bouton, {S_INIT} chargé, {S_SCREEN} écran, {S_SHOWN} écran affiché, {S_BACK} retour,",
            f"// {S_SCROLL}–{S_SCROLL + 2} défilement, {S_BOTTOM} bas du contenu, {S_ALERT}–{S_ALERT_M} alerte, {S_FOCUS} focus, {S_FIRST}+ état de l'app.",
            "",
            "#base <std***ComTpe***SlulFrmt***[ DrvAPIInterCon, DrvManSpec ]>;",
            "#base <MaratineKit>;",
            "",
            "rel op Titre: [k i32] [",
        ]
        for sc in screens:
            L.append(f"    if (k == {sc.index}) [ ret {mstr(sc.title or human(sc.name))}; ];")
        L += ['    ret "";', "];", ""]
        L += ["rel op Charger: [win i32] ["]
        L += [f"    let _: <i32> = <{sc.module}***Charger>(win);" for sc in screens]
        L += [
            f"    let _: <i32> = <DrvAPIInterCon***WinStateSet***>(win, {S_SCREEN}, {first.index});",
            f"    let _: <i32> = <DrvAPIInterCon***WinStateSet***>(win, {S_SHOWN}, 0 - 1);",
            f"    let _: <i32> = <DrvAPIInterCon***WinStateSet***>(win, {S_INIT}, 1);",
            "    ret 0;", "];", "",
        ]
        # Alertes : la liste peut grandir pendant la traduction des boutons.
        L += ["/// Bouton d'une alerte : `quoi` 1 annuler, 2 valider.", "rel op Alerte: [win i32, id i32, quoi i32] ["]
        k = 0
        while k < len(self.alerts):
            sc, ok, cancel, path = self.alerts[k]
            for what, entry in ((2, ok), (1, cancel)):
                if entry and entry[1]:
                    ctx = Ctx(self, sc, indent=2, path=path)
                    self.run(ctx, entry[1])
                    L += [f"    if (id == {k + 1} && quoi == {what}) ["] + ctx.out + ["    ];"]
            k += 1
        L += ["    ret 0;", "];", ""]
        L += ["rel op AlerteOk: [id i32] ["]
        L += [f"    if (id == {i + 1}) [ ret {mstr(a[1][0])}; ];" for i, a in enumerate(self.alerts)]
        L += ['    ret "OK";', "];", "", "rel op AlerteAnnuler: [id i32] ["]
        L += [f"    if (id == {i + 1}) [ ret {mstr(a[2][0])}; ];" for i, a in enumerate(self.alerts) if a[2]]
        L += ["    ret nullptr;", "];", ""]
        L += [
            "rel op Render: [ctx string, fnt ptr] [",
            "    let enc: <i32> = <MaratineKit***MGC***Render***BeginFrame>();",
            "    let drw: <i32> = <DrvAPIInterCon***MgcDrawableNext***()>;",
            "    let sw: <i32> = <DrvAPIInterCon***MgcDrawableWidth***>(drw);",
            "    let sh: <i32> = <DrvAPIInterCon***MgcDrawableHeight***>(drw);",
            "    let kX: <i32> = <MaratineKit***ShiUI***Widget***KX>(sw, sh);",
            "    let kY: <i32> = <MaratineKit***ShiUI***Widget***KY>(sw, sh);",
            "    let kU: <i32> = <MaratineKit***ShiUI***Frame***KU>(kX, kY);",
            "    let P: <i32> = <MaratineKit***ShiUI***Frame***LayoutPortrait>(sw, sh);",
            "    let win: <i32> = <DrvAPIInterCon***WindowManSelf***()>;",
            "    let _: <i32> = <MaratineKit***ShiUI***Frame***Background>(sw, sh, <MaratineKit***ShiUI***Theme***BgDesktop>(), kU);",
            "    if (win >= 0) [",
            f"        if (<DrvAPIInterCon***WinStateGet***>(win, {S_INIT}) == 0) [ let _: <i32> = <TemplateView***Charger>(win); ];",
            "        let mx: <i32> = <DrvAPIInterCon***PointerGetX***()>;",
            "        let my: <i32> = <DrvAPIInterCon***PointerGetY***()>;",
            "        let btn: <i32> = <DrvAPIInterCon***PointerGetBtn***()>;",
            "        let tick: <i32> = <DrvAPIInterCon***MgcFrameTick***()>;",
            "        var kc: <i32> = <DrvAPIInterCon***KeyGetCode***()>;",
            "        var click: <i32> = 0;",
            f"        let prev: <i32> = <DrvAPIInterCon***WinStateGet***>(win, {S_BTN});",
            f"        let _: <i32> = <DrvAPIInterCon***WinStateSet***>(win, {S_BTN}, btn);",
            "        if ((btn & 1) != 0 && (prev & 1) == 0) [ click = 1; ];",
            "        /// Une alerte ouverte reçoit seule les gestes.",
            f"        let alerte: <i32> = <DrvAPIInterCon***WinStateGet***>(win, {S_ALERT});",
            "        var pclick: <i32> = click;",
            "        var pbtn: <i32> = btn;",
            "        if (alerte != 0) [ pclick = 0; pbtn = 0; kc = 0; ];",
            "",
            f"        let ecran: <i32> = <DrvAPIInterCon***WinStateGet***>(win, {S_SCREEN});",
            f"        if (ecran != <DrvAPIInterCon***WinStateGet***>(win, {S_SHOWN})) [",
            f"            let _: <i32> = <DrvAPIInterCon***WinStateSet***>(win, {S_SHOWN}, ecran);",
            f"            let _: <i32> = <DrvAPIInterCon***WinStateSet***>(win, {S_FOCUS}, 0);",
            f"            let _: <i32> = <DrvAPIInterCon***WinStateSet***>(win, {S_SCROLL}, 0);",
            f"            let _: <i32> = <DrvAPIInterCon***WinStateSet***>(win, {S_BOTTOM}, 0);",
        ]
        L += [f"            if (ecran == {sc.index}) [ let _: <i32> = <{sc.module}***Afficher>(win); ];" for sc in screens]
        L += [
            "        ];",
            "",
            f'        let _: <i32> = <MaratineKit***ShiUI***Nav***PaneList>("{self.name}", {mstr(human(self.name))}, {n}, P, 0, kX, kY, kU, fnt, mx, my);',
            "        var i: <i32> = 0;",
            f"        loop (i < {n}) [",
            "            var choisi: <i32> = 0;",
            "            if (i == ecran) [ choisi = 1; ];",
            f'            let sur: <i32> = <MaratineKit***ShiUI***Nav***RowList>(i, {n}, ecran, P, <MaratineKit***ShiUI***Widget***Ico>("menu"), <TemplateView***Titre>(i), choisi, 0, kX, kY, kU, fnt, mx, my);',
            "            if (sur != 0 && pclick != 0 && choisi == 0) [",
            f"                let _: <i32> = <DrvAPIInterCon***WinStateSet***>(win, {S_BACK}, ecran);",
            f"                let _: <i32> = <DrvAPIInterCon***WinStateSet***>(win, {S_SCREEN}, i);",
            "                pclick = 0;",
            "            ];",
            "            i = i + 1;",
            "        ];",
            "",
            f"        let secY: <i32> = <MaratineKit***ShiUI***Widget***PageTop>({n}, P, 0);",
            "        var clipY: <i32> = 8;",
            f"        if (P != 0) [ clipY = <MaratineKit***ShiUI***Widget***NavH>({n}, 1) + 8; ];",
            f"        let bas: <i32> = <DrvAPIInterCon***WinStateGet***>(win, {S_BOTTOM});",
            f"        let off: <i32> = <MaratineKit***ShiUI***Widget***Scroll>(win, {S_SCROLL}, 0, clipY, bas, sh, kY, my, pbtn, pclick);",
            "        if (<MaratineKit***ShiUI***Widget***Below>(clipY, kY, my) == 0) [ pclick = 0; ];",
            "        let _: <i32> = <MaratineKit***ShiUI***Widget***ClipBegin>(clipY, kY, sw, sh);",
            "        let x: <i32> = <MaratineKit***ShiUI***Widget***ColX>(P, 0);",
            "        let w: <i32> = <MaratineKit***ShiUI***Widget***WideW>(P);",
            "        let _: <i32> = <MaratineKit***ShiUI***Widget***Section>(0, 0, kX, kY, x, (secY - off), w, <TemplateView***Titre>(ecran), fnt);",
            "        var fin: <i32> = 0;",
        ]
        L += [f"        if (ecran == {sc.index}) [ fin = <{sc.module}***Dessiner>(win, x, (secY + 60 - off), w, kX, kY, fnt, mx, my, pbtn, pclick, kc, tick); ];" for sc in screens]
        L += [
            f"        let _: <i32> = <DrvAPIInterCon***WinStateSet***>(win, {S_BOTTOM}, (fin + off));",
            "        let _: <i32> = <MaratineKit***ShiUI***Widget***ClipEnd>();",
            "",
            "        if (alerte != 0) [",
            "            let aw: <i32> = <MaratineKit***ShiUI***Frame***S>(kU, 460);",
            "            let ah: <i32> = <MaratineKit***ShiUI***Frame***S>(kU, 220);",
            f"            let r: <i32> = <MaratineKit***ShiUI***Controls***Dialog>(((sw - aw) / 2), ((sh - ah) / 2), aw, ah, <UIKitTexte***Lire>(win, {S_ALERT_T}), <UIKitTexte***Lire>(win, {S_ALERT_M}), <TemplateView***AlerteAnnuler>(alerte), <TemplateView***AlerteOk>(alerte), fnt, kU, mx, my, btn);",
            "            if (r != 0 && click != 0) [",
            f"                let _: <i32> = <DrvAPIInterCon***WinStateSet***>(win, {S_ALERT}, 0);",
            "                let _: <i32> = <TemplateView***Alerte>(win, alerte, r);",
            "            ];",
            "        ];",
            "    ];",
            "",
            "    let done: <i32> = <MaratineKit***MGC***Render***EndFrame>(enc);",
            "    if (done != 0) [ ret 1; ];",
            "    ret 0;",
            "];",
            "",
            "rel op Destroy: [] [ ret 0; ];",
            "",
        ]
        return "\n".join(L)


def human(name):
    s = re.sub(r"(ViewController|Controller)$", "", name) or name
    return re.sub(r"([a-z0-9])([A-Z])", r"\1 \2", s)


# --------------------------------------------------------------------------- #
# Fichiers fixes de l'app
# --------------------------------------------------------------------------- #

TEXTE_MARA = r'''// UIKitTexte — chaînes, saisie et nombres des apps converties depuis UIKit.
// Chaque chaîne d'état a un tampon de 256 octets, dont l'adresse est rangée dans
// WinState (fenêtre `win`, emplacement `slot`). Nombres à virgule : millièmes.

#base <std***ComTpe***SlulFrmt***[ DrvAPIInterCon, DrvManSpec ]>;
#base <MaratineKit>;

rel op Tampon: [win i32, slot i32] [
    var b: <ptr> = <DrvAPIInterCon***WinStateGet***>(win, slot);
    if (b == nullptr) [
        b = <DrvAPIInterCon***MemAlloc***>(256, 0, 8);
        if (b != nullptr) [ let _: <i32> = <DrvAPIInterCon***WinStateSet***>(win, slot, b); ];
    ];
    ret b;
];

rel op Lire: [win i32, slot i32] [
    let b: <ptr> = <UIKitTexte***Tampon>(win, slot);
    if (b == nullptr) [ ret ""; ];
    ret b;
];

rel op Ecrire: [win i32, slot i32, s ptr] [
    let b: <ptr> = <UIKitTexte***Tampon>(win, slot);
    if (b == nullptr) [ ret 0; ];
    /// Copie d'abord : `s` peut être ce même tampon.
    let t: <ptr> = <DrvManSpec***StrConcat***>(s, "");
    var n: <i32> = <DrvManSpec***StrLen***>(t);
    if (n > 255) [ n = 255; ];
    if (n > 0) [ let _: <i32> = <DrvAPIInterCon***MemCopy***>(b, t, n); ];
    let _: <i32> = <DrvAPIInterCon***MemWrite8***>(b, n, 0);
    ret 1;
];

// Touche — ajoute la touche `kc` au texte. Rend 1 si le texte a changé, 2 sur Entrée.
rel op Touche: [win i32, slot i32, kc i32] [
    if (kc == 13) [ ret 2; ];
    let b: <ptr> = <UIKitTexte***Tampon>(win, slot);
    if (b == nullptr) [ ret 0; ];
    var n: <i32> = <DrvManSpec***StrLen***>(b);
    if (kc == 8) [
        if (n == 0) [ ret 0; ];
        n = n - 1;
        /// Octets de suite UTF-8 (128 à 191) : tout le caractère s'efface.
        loop (n > 0 && (<DrvAPIInterCon***MemRead8***>(b, n) & 192) == 128) [ n = n - 1; ];
        let _: <i32> = <DrvAPIInterCon***MemWrite8***>(b, n, 0);
        ret 1;
    ];
    if (kc < 32 || kc == 127) [ ret 0; ];
    if (kc > 2047 || n > 252) [ ret 0; ];
    if (kc < 128) [
        let _: <i32> = <DrvAPIInterCon***MemWrite8***>(b, n, kc);
        let _: <i32> = <DrvAPIInterCon***MemWrite8***>(b, (n + 1), 0);
        ret 1;
    ];
    let _: <i32> = <DrvAPIInterCon***MemWrite8***>(b, n, (192 + (kc / 64)));
    let _: <i32> = <DrvAPIInterCon***MemWrite8***>(b, (n + 1), (128 + (kc & 63)));
    let _: <i32> = <DrvAPIInterCon***MemWrite8***>(b, (n + 2), 0);
    ret 1;
];

// Masque — autant de points que de caractères (champ de mot de passe).
rel op Masque: [s ptr] [
    let n: <i32> = <DrvManSpec***StrLen***>(s);
    var i: <i32> = 0;
    var out: <ptr> = "";
    loop (i < n) [
        if ((<DrvManSpec***StrCharAt***>(s, i) & 192) != 128) [ out = <DrvManSpec***StrConcat***>(out, "•"); ];
        i = i + 1;
    ];
    ret out;
];

// Decimal — millièmes vers texte, `dec` décimales (0 à 3), ou -1 : sans zéros inutiles.
rel op Decimal: [v i32, dec i32] [
    var a: <i32> = v;
    var signe: <ptr> = "";
    if (a < 0) [ a = 0 - a; signe = "-"; ];
    var d: <i32> = dec;
    if (d < 0) [
        d = 3;
        if ((a - ((a / 10) * 10)) == 0) [ d = 2; ];
        if ((a - ((a / 100) * 100)) == 0) [ d = 1; ];
        if ((a - ((a / 1000) * 1000)) == 0) [ d = 0; ];
    ];
    var pas: <i32> = 1;
    if (d == 2) [ pas = 10; ];
    if (d == 1) [ pas = 100; ];
    if (d == 0) [ pas = 1000; ];
    a = (a + (pas / 2)) / pas;
    let unite: <i32> = 1000 / pas;
    let ent: <i32> = a / unite;
    var out: <ptr> = <DrvManSpec***StrConcat***>(signe, <DrvManSpec***IntToStr***>(ent));
    if (d == 0) [ ret out; ];
    let reste: <i32> = a - (ent * unite);
    out = <DrvManSpec***StrConcat***>(out, ".");
    if (d >= 2 && reste < (unite / 10)) [ out = <DrvManSpec***StrConcat***>(out, "0"); ];
    if (d == 3 && reste < 10) [ out = <DrvManSpec***StrConcat***>(out, "0"); ];
    ret <DrvManSpec***StrConcat***>(out, <DrvManSpec***IntToStr***>(reste));
];

// LireDecimal — « 12.5 » ou « 12,5 » vers 12500 (0 si illisible).
rel op LireDecimal: [s ptr] [
    if (<UIKitTexte***EstNombre>(s) == 0) [ ret 0; ];
    let n: <i32> = <DrvManSpec***StrLen***>(s);
    var i: <i32> = 0;
    var v: <i32> = 0;
    var unite: <i32> = 1000;
    var point: <i32> = 0;
    var neg: <i32> = 0;
    loop (i < n) [
        let c: <i32> = <DrvManSpec***StrCharAt***>(s, i);
        if (c == 45) [ neg = 1; ];
        if (c == 46 || c == 44) [ point = 1; ];
        if (c >= 48 && c <= 57) [
            if (point == 0) [ v = (v * 10) + ((c - 48) * 1000); ];
            if (point != 0) [ unite = unite / 10; v = v + ((c - 48) * unite); ];
        ];
        i = i + 1;
    ];
    if (neg != 0) [ ret 0 - v; ];
    ret v;
];

// EstNombre — 1 si `s` est un nombre écrit en chiffres.
rel op EstNombre: [s ptr] [
    let n: <i32> = <DrvManSpec***StrLen***>(s);
    var i: <i32> = 0;
    var chiffres: <i32> = 0;
    var points: <i32> = 0;
    loop (i < n) [
        let c: <i32> = <DrvManSpec***StrCharAt***>(s, i);
        var bon: <i32> = 0;
        if (c >= 48 && c <= 57) [ bon = 1; chiffres = chiffres + 1; ];
        if (c == 46 || c == 44) [ bon = 1; points = points + 1; ];
        if (c == 45 && i == 0) [ bon = 1; ];
        if (bon == 0) [ ret 0; ];
        i = i + 1;
    ];
    if (chiffres == 0 || points > 1) [ ret 0; ];
    ret 1;
];

rel op Min: [a i32, b i32] [ if (a < b) [ ret a; ]; ret b; ];
rel op Max: [a i32, b i32] [ if (a > b) [ ret a; ]; ret b; ];
rel op Absolu: [a i32] [ if (a < 0) [ ret 0 - a; ]; ret a; ];
rel op Borne: [v i32, lo i32, hi i32] [
    if (v < lo) [ ret lo; ];
    if (v > hi) [ ret hi; ];
    ret v;
];

rel op Destroy: [] [ ret 0; ];
'''

OENTRY_MARA = '''#base <std***core***self***[ RegistrationRoot, CaseComponentActivity ]>;
#base <MaratineKit>;
#include <std***gcc***arch***[ ArchitectureInfo ]>;

rel cl OEntry: <[string RegistrationRoot]>t [

    let ObtProcess: <[string PIDActivity]>        = <MaratineKit***PIDActivity***ObtInfo>;
    let PAccess:    <[string AuthARoot]>           = <MaratineKit***AuthARoot>;

    let ResLayout:    <[string CaseComponentActivity]>                     = ObtProcess(<MaratineKit***RenRootUI>);
    let RenderRootUI: <[string RegistrationRoot***[ SRIDAtt, KeyReg, PAccessAuth ]]> = PAccess(ResLayout);

    let ArchInfo:     <[string ArchitectureInfo]> = <gcc***archInfo***()>;
    log: ArchInfo;

    let Architecture: <string> = ArchInfo;
    let AppMain: <i32> = <std***core***self***LAPrevent***Launch>(Architecture);
    ret AppMain;
];
'''

LAPREVENT_MARA = '''#base <std***core***self***[ AppLifecycle, ComponentView, RenderContext ]>;
#base <std***ComTpe***SlulFrmt***[ DrvAPIInterCon, DrvManSpec ]>;
#base <MaratineKit>;
#base <std***core***self***[ TemplateView ]>;

// @APP@ — cycle de vie de l'app.
rel op LAPrevent: <[string AppLifecycle]>t [

    var Architecture: <string> = "";
    var _ctx:         <string> = "";

    rel op Launch: [arch string] [
        Architecture = arch;
        log: "@APP@: demarrage - arch " + arch;

        _ctx = <MaratineKit***RenderContext***New()>;

        var fnt: <ptr> = <DrvAPIInterCon***FontLoad***>("SDC:/assets/fonts/ShiSans-Sonoma.ttf");
        if (fnt == nullptr) [ fnt = <DrvAPIInterCon***FontGetDefault***>(); ];

        var running: <bool> = true;
        loop (running) [
            let renderResult: <i32> = <TemplateView***Render>(_ctx, fnt);

            if (renderResult != 0) [ running = false; ];
        ];

        let _: <i32> = self***onDestroy();
        ret 0;
    ];

    rel op onPause: [] [
        let _: <i32> = <MaratineKit***RenderContext***Suspend()>;
        ret 0;
    ];

    rel op onResume: [] [
        let _: <i32> = <MaratineKit***RenderContext***Resume()>;
        ret 0;
    ];

    rel cl onDestroy: [] [
        let _: <i32> = <MaratineKit***RenderContext***Destroy()>;
        log: "@APP@: arrete";
        ret 0;
    ];
];
'''

MARASET = '''package:
  name: base***@APP@
  version: v1 SLURA build 26122612
  build: 26122612

metadata:
  bundle: marep
  target: amd64
  attributes:
    SRID: SRID_@ID@
    Marav: 0.1 build 26122612
    icon: @APP@.slasset/@APP@.png
    display_name: "@TITRE@"
    diamond_color: "0x337699CE"
    diamond_layers: 2
    description: |
      @APP@ - app UIKit convertie en Maratine.
    slura_min: 1
    slura_max: 5.0

  entry: OEntry
  lifecycle: LAPrevent

  permissions:
    - mgc.device
    - mgc.render
    - mgc.present

  assets:
    - @APP@.slasset/

dependencies:
  basecon:
    base***LAPrevent: 1.0.0
    base***OEntry: 1.0.0

resources:
  - path: RAbstractallowing.xml
    type: xml
    description: "Règles d'autorisation abstraites pour le sandbox Slura."

dock_menu_items: "@TITRE@|About|@ShiLauncher"

scripts:
  postinstall: |
    slura-reg add --srid ${metadata.attributes.SRID}
'''

RABSTRACT = '''<?xml version='1.0' encoding='utf-8'?>
<RAbstractallowing>
    <SRID>SRID_@ID@</SRID>
    <Publisher>Vyft Ltd</Publisher>
    <Location>Manchester, UK</Location>
    <AllowedSRIDs>
        <SRID>SRID_@ID@</SRID>
        <SRID>SRID_shilauncher</SRID>
    </AllowedSRIDs>
    <!-- Entitlements MGC : dessin dans le drawable de la fenêtre. -->
    <Entitlements>
        <Entitlement name="com.slura.mgc.device"/>
        <Entitlement name="com.slura.mgc.render"/>
        <Entitlement name="com.slura.mgc.present"/>
    </Entitlements>
    <Permissions>
    </Permissions>
    <DriverDeps />
</RAbstractallowing>
'''


def fill(text, name, title):
    # « @ShiLauncher » est une entrée du menu du dock, pas un champ à remplir.
    return text.replace("@APP@", name).replace("@ID@", name.lower()).replace("@TITRE@", title.replace('"', "'"))


# --------------------------------------------------------------------------- #
# Images
# --------------------------------------------------------------------------- #

def png_size(path):
    try:
        with open(path, "rb") as f:
            head = f.read(24)
    except OSError:
        return (0, 0)
    return struct.unpack(">II", head[16:24]) if head[:8] == b"\x89PNG\r\n\x1a\n" else (0, 0)


def find_assets(root):
    """Images des .xcassets : nom → plus grand PNG ; et icône de l'app."""
    images, icon = {}, None
    for d in root.rglob("*"):
        if not d.is_dir() or d.suffix not in (".imageset", ".appiconset") or SKIP_DIRS & set(d.parts):
            continue
        pngs = [p for p in d.glob("*.png") if png_size(p) != (0, 0)]
        if not pngs:
            continue
        best = max(pngs, key=lambda p: png_size(p)[0])
        if d.suffix == ".imageset":
            images[d.stem] = best
        elif icon is None or png_size(best) > png_size(icon):
            icon = best
    return images, icon


def asset_file(name):
    return re.sub(r"[^\w-]", "_", name) + ".png"


def plain_icon(size=256):
    """Icône unie aux coins arrondis, pour un projet sans AppIcon."""
    r = size // 4
    rows = bytearray()
    for y in range(size):
        rows.append(0)
        for x in range(size):
            dx = max(r - x, x - (size - 1 - r), 0)
            dy = max(r - y, y - (size - 1 - r), 0)
            rows += bytes((0x76, 0x99, 0xCE, 255 if dx * dx + dy * dy <= r * r else 0))

    def chunk(tag, data):
        return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", size, size, 8, 6, 0, 0, 0))
            + chunk(b"IDAT", zlib.compress(bytes(rows), 9)) + chunk(b"IEND", b""))


# --------------------------------------------------------------------------- #
# Programme
# --------------------------------------------------------------------------- #

def project_files(root, *suffixes):
    return sorted(p for p in root.rglob("*") if p.suffix in suffixes and p.is_file()
                  and not SKIP_DIRS & set(p.relative_to(root).parts)
                  and not re.search(r"(Tests|UITests)([\\/]|$)", str(p.relative_to(root).parent)))


def first_from_code(root, screens):
    """rootViewController posé dans SceneDelegate / AppDelegate."""
    for p in project_files(root, ".swift"):
        if "Delegate" not in p.name:
            continue
        text = p.read_text(encoding="utf-8", errors="replace")
        for name in screens:
            if re.search(rf"\b{re.escape(name)}\s*\(", text):
                return name
    return None


def report(path, gen, notes):
    L = [f"# {gen.name} : conversion UIKit vers Maratine", "",
         f"- Écrans : {len(gen.screens)}",
         f"- Contrôles : {sum(len(s.controls) for s in gen.screens.values())}",
         f"- Instructions traduites : {gen.done}",
         f"- Points à reprendre à la main : {len(notes)}",
         f"- État utilisé : {gen.next_slot - S_FIRST} emplacements sur {S_LAST - S_FIRST + 1}", "",
         "Les contraintes Auto Layout ne sont pas reproduites : les contrôles sont empilés dans l'ordre d'ajout.", ""]
    if notes:
        L += ["| Fichier | Ligne | Code Swift | Raison |", "|---|---|---|---|"]
        for f, line, code, why in notes:
            L.append(f"| {f} | {line or ''} | `{comment(code).replace('|', '/').replace('`', '')}` | {str(why).replace('|', '/')} |")
    path.write_text("\n".join(L) + "\n", encoding="utf-8")


def main():
    ap = argparse.ArgumentParser(description="Convertit un projet Swift / UIKit pur en app Maratine (.marep)")
    ap.add_argument("project", help="dossier du projet Xcode")
    ap.add_argument("output_dir", nargs="?", default=DEFAULT_OUTPUT_DIR, help="dossier où créer <NOM>.marep")
    ap.add_argument("--name", help="nom de l'app")
    ap.add_argument("--main", dest="first", help="classe du premier écran")
    ap.add_argument("--force", action="store_true", help="remplace l'app si elle existe")
    ap.add_argument("--strict", action="store_true", help="échoue s'il reste du code non traduit")
    ap.add_argument("--build", action="store_true", help="compile avec marai build")
    args = ap.parse_args()

    root = Path(args.project).resolve()
    if not root.is_dir():
        sys.exit(f"ERREUR : projet introuvable : {root}")
    xcode = next(iter(sorted(root.glob("*.xcodeproj"))), None)
    name = re.sub(r"\W", "", args.name or (xcode.stem if xcode else root.name))
    if not name or name[0].isdigit():
        sys.exit("ERREUR : nom d'app invalide, en donner un avec --name")
    app = Path(args.output_dir) / f"{name}.marep"
    if app.exists() and not args.force:
        sys.exit(f"ERREUR : {app} existe déjà (--force pour le remplacer)")

    # Lecture du projet.
    classes, notes = {}, []
    for p in project_files(root, ".swift"):
        try:
            Parser(p.read_text(encoding="utf-8", errors="replace")).file(classes, notes, p)
        except SwiftError as err:
            notes.append((p.name, err.line, "", f"fichier lu en partie : {err}"))
    screens = {c.name: Screen(c) for c in classes.values() if is_controller(c, classes)}
    initial = None
    for p in project_files(root, ".storyboard", ".xib"):
        hit = parse_storyboard(p, screens, classes, notes)
        if hit and (initial is None or p.stem == "Main"):
            initial = hit
    if not screens:
        sys.exit("ERREUR : aucun UIViewController ni storyboard trouvé dans ce projet")

    assets, icon = find_assets(root)
    gen = Generator(name, screens, classes, notes, assets)
    for sc in screens.values():
        gen.find_controls(sc)
        gen.variables(sc)
        gen.settings(sc)
        gen.collect_actions(sc)
    first = args.first or initial or first_from_code(root, screens) or next(iter(screens))
    if first not in screens:
        sys.exit(f"ERREUR : écran « {first} » introuvable. Écrans : {', '.join(screens)}")

    # Traduction complète avant toute écriture sur le disque.
    modules = {sc.module: gen.screen_module(sc) for sc in screens.values()}
    modules["TemplateView"] = gen.main_module(screens[first])
    modules["UIKitTexte"] = TEXTE_MARA
    modules["OEntry"] = OENTRY_MARA
    modules["LAPrevent"] = fill(LAPREVENT_MARA, name, name)

    if app.is_dir():
        shutil.rmtree(app)
    elif app.exists():
        app.unlink()
    base, slasset = app / "base", app / f"{name}.slasset"
    base.mkdir(parents=True)
    slasset.mkdir()
    for module, text in modules.items():
        (base / f"{module}.mara").write_text(text, encoding="utf-8", newline="\n")
    (app / "Maraset.yaml").write_text(fill(MARASET, name, human(name)), encoding="utf-8", newline="\n")
    (app / "RAbstractallowing.xml").write_text(fill(RABSTRACT, name, name), encoding="utf-8", newline="\n")
    if icon:
        shutil.copy2(icon, slasset / f"{name}.png")
    else:
        (slasset / f"{name}.png").write_bytes(plain_icon())
    for image in sorted(gen.used_assets):
        shutil.copy2(assets[image], slasset / asset_file(image))

    notes = list(dict.fromkeys(notes))
    rapport = app.parent / f"{name}_rapport.md"
    report(rapport, gen, notes)
    print(f"{app}")
    print(f"  {len(screens)} écran(s), premier : {first}")
    print(f"  {gen.done} instruction(s) traduite(s), {len(notes)} point(s) à reprendre : {rapport}")

    if args.build:
        marai = shutil.which("marai") or "marai"
        out = app.parent / "build_uikit"
        out.mkdir(exist_ok=True)
        code = subprocess.run([marai, "build", app.name, f"--out-dir={out}"], cwd=app.parent).returncode
        if code:
            sys.exit(code)
    if args.strict and notes:
        sys.exit(1)


if __name__ == "__main__":
    main()
