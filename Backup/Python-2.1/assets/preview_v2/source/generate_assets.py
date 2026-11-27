"""Локальная генерация оригинальных векторных ассетов Spellcraft Diner.
Запуск: python generate_assets.py (нужен resvg-py). Игровые файлы не изменяются.
"""
from pathlib import Path
import math
import random
import resvg_py

ROOT = Path(__file__).resolve().parents[1]
OUTLINE = "#251d35"
GOLD = "#e9bd62"


def emit(folder: str, name: str, width: int, height: int, defs: str, body: str) -> None:
    target = ROOT / folder
    target.mkdir(parents=True, exist_ok=True)
    document = f'''<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">
<defs>{defs}</defs>{body}</svg>'''
    svg_path = target / f"{name}.svg"
    png_path = target / f"{name}.png"
    svg_path.write_text(document, encoding="utf-8")
    png_path.write_bytes(resvg_py.svg_to_bytes(svg_string=document, width=width, height=height))


def stars(points, color="#ffe6a0") -> str:
    return "".join(f'<path d="M{x} {y-s}L{x+s*.28} {y-s*.28}L{x+s} {y}L{x+s*.28} {y+s*.28}L{x} {y+s}L{x-s*.28} {y+s*.28}L{x-s} {y}L{x-s*.28} {y-s*.28}Z" fill="{color}" opacity="{o}"/>' for x, y, s, o in points)


# ---------------------------------------------------------------------------
# Зелья
# ---------------------------------------------------------------------------
POTIONS = [
    ("phoenix_fire", ("#ffd45d", "#f05a35", "#7d163c"), "fire"),
    ("glacier_heart", ("#c2fbff", "#39c9ed", "#2452a4"), "ice"),
    ("moonlight", ("#f2ddff", "#a78aee", "#353578"), "moon"),
    ("verdant_life", ("#d8f68b", "#48bd79", "#12615d"), "leaf"),
    ("void_cosmos", ("#d985ff", "#7133ad", "#161334"), "void"),
    ("prismatic_wish", ("#fff0a8", "#54e0df", "#c54eaf"), "prism"),
]


def potion_decoration(kind: str) -> str:
    if kind == "fire":
        return '''<path d="M258 457C196 422 196 357 238 318C226 364 260 364 252 303C294 331 304 365 291 397C320 376 329 342 316 313C365 373 333 450 278 466Z" fill="#ffdc70" opacity=".86"/>
<path d="M258 437C230 408 242 380 263 356C258 387 289 392 277 428Z" fill="#fff5c0"/>
<path d="M240 343Q198 318 176 340Q211 342 226 370M291 350Q332 320 351 342Q318 345 303 374" fill="none" stroke="#ffb441" stroke-width="10" stroke-linecap="round"/>''' + stars([(190,265,10,.8),(328,279,8,.7),(210,480,7,.65)])
    if kind == "ice":
        crystals = [(190,405,35,105,-12),(250,390,44,160,4),(310,420,31,112,15)]
        out = ""
        for x,y,w,h,a in crystals:
            out += f'<g transform="rotate({a} {x} {y})"><path d="M{x} {y-h/2}L{x+w/2} {y-h/5}L{x+w*.35} {y+h/2}L{x-w*.35} {y+h/2}L{x-w/2} {y-h/5}Z" fill="#c8f8ff" opacity=".72" stroke="#efffff" stroke-width="3"/><path d="M{x} {y-h/2}V{y+h/2}M{x-w/2} {y-h/5}L{x+w*.35} {y+h/2}M{x+w/2} {y-h/5}L{x-w*.35} {y+h/2}" stroke="#65bfe4" stroke-width="2" opacity=".8"/></g>'
        return out + stars([(190,265,8,.8),(320,292,12,.75),(337,475,7,.7)], "#e9ffff")
    if kind == "moon":
        return '''<circle cx="258" cy="360" r="82" fill="#fff0b5" opacity=".92"/><circle cx="294" cy="326" r="81" fill="#66509d" opacity=".92"/>
<path d="M162 431Q253 389 349 426" fill="none" stroke="#e8d4ff" stroke-width="5" opacity=".55"/>''' + stars([(187,295,12,.85),(323,407,11,.8),(214,468,8,.75),(318,272,7,.8),(173,387,6,.7)], "#fff1bd")
    if kind == "leaf":
        return '''<path d="M255 471Q249 392 270 315" fill="none" stroke="#dcf2a1" stroke-width="10" stroke-linecap="round"/>
<path d="M264 362Q208 357 190 310Q242 302 267 341Z" fill="#b8eb89" stroke="#e4f7b5" stroke-width="3"/>
<path d="M263 405Q318 397 340 348Q286 343 261 382Z" fill="#71d494" stroke="#d4f5ac" stroke-width="3"/>
<path d="M268 321Q290 280 326 284Q318 324 273 339Z" fill="#d2ee83"/>
<circle cx="206" cy="441" r="8" fill="#e7ffc4" opacity=".65"/><circle cx="320" cy="453" r="5" fill="#e7ffc4" opacity=".65"/>''' + stars([(190,270,7,.7),(324,292,8,.7)], "#efffc5")
    if kind == "void":
        out = '''<ellipse cx="256" cy="370" rx="116" ry="57" fill="none" stroke="#d28aff" stroke-width="8" opacity=".45" transform="rotate(-18 256 370)"/><ellipse cx="256" cy="370" rx="92" ry="41" fill="none" stroke="#ffb0dc" stroke-width="4" opacity=".5" transform="rotate(28 256 370)"/><circle cx="256" cy="370" r="51" fill="#130e28"/><circle cx="256" cy="370" r="36" fill="#271344"/><circle cx="243" cy="355" r="12" fill="#d879ff" opacity=".7"/>'''
        return out + stars([(174,293,8,.9),(334,305,10,.85),(181,451,7,.8),(330,462,6,.85),(286,259,5,.7)], "#f6ccff")
    return '''<path d="M151 425Q215 297 349 335" fill="none" stroke="#68f0e6" stroke-width="29" opacity=".65"/><path d="M157 454Q237 331 351 371" fill="none" stroke="#ffe784" stroke-width="26" opacity=".68"/><path d="M173 476Q252 369 343 408" fill="none" stroke="#ff87cf" stroke-width="25" opacity=".65"/><path d="M257 278L275 329L329 330L287 363L301 415L257 385L211 415L226 362L184 330L239 329Z" fill="#fff7cf" opacity=".87"/>''' + stars([(178,283,9,.9),(336,286,8,.8),(329,477,8,.8)], "#ffffff")


def make_potions() -> None:
    for index, (name, colors, kind) in enumerate(POTIONS):
        c1, c2, c3 = colors
        body_paths = [
            "M209 163Q174 190 157 246Q131 331 149 456Q159 540 256 551Q353 540 363 456Q381 331 355 246Q338 190 303 163Z",
            "M205 163L158 242L144 439L183 530L256 556L329 530L368 439L354 242L307 163Z",
            "M214 163Q185 207 190 260Q126 365 162 485Q184 548 256 552Q328 548 350 485Q386 365 322 260Q327 207 298 163Z",
            "M207 163Q165 207 158 277Q121 384 157 486Q190 551 256 551Q322 551 355 486Q391 384 354 277Q347 207 305 163Z",
            "M205 163L156 260L143 448L192 539L256 557L320 539L369 448L356 260L307 163Z",
            "M210 163Q162 209 171 276Q118 358 151 480Q179 550 256 556Q333 550 361 480Q394 358 341 276Q350 209 302 163Z",
        ]
        body = body_paths[index]
        defs = f'''<linearGradient id="glass" x1="0" y1="0" x2="1" y2="1"><stop stop-color="#e9fbff" stop-opacity=".52"/><stop offset=".35" stop-color="#9cc8df" stop-opacity=".12"/><stop offset=".72" stop-color="#402957" stop-opacity=".28"/><stop offset="1" stop-color="#d9f4ff" stop-opacity=".42"/></linearGradient>
<linearGradient id="liquid" x1="0" y1="0" x2="0" y2="1"><stop stop-color="{c1}"/><stop offset=".5" stop-color="{c2}"/><stop offset="1" stop-color="{c3}"/></linearGradient>
<linearGradient id="gold" x1="0" y1="0" x2="1" y2="1"><stop stop-color="#fff0a6"/><stop offset=".3" stop-color="#c98b37"/><stop offset=".55" stop-color="#ffe298"/><stop offset="1" stop-color="#8a5429"/></linearGradient>
<clipPath id="bottle"><path d="{body}"/></clipPath>'''
        stopper = '<path d="M219 69L229 27L256 8L283 27L293 69Z" fill="url(#gold)" stroke="#51334a" stroke-width="6"/><path d="M235 56L256 26L276 56Z" fill="#fff0ae" opacity=".38"/>' if kind != "ice" else '<path d="M222 70L220 31L245 39L256 5L270 40L294 27L289 70Z" fill="#c8f5ff" stroke="#55759b" stroke-width="6"/>'
        decor = potion_decoration(kind)
        content = f'''<ellipse cx="256" cy="568" rx="130" ry="18" fill="{c2}" opacity=".13"/>
<path d="{body}" fill="none" stroke="{c2}" stroke-width="26" opacity=".11"/>
<path d="M213 68H299V178H213Z" fill="url(#glass)" stroke="#b8d5e6" stroke-opacity=".65" stroke-width="6"/>
<g clip-path="url(#bottle)"><rect x="125" y="275" width="265" height="300" fill="url(#liquid)"/><path d="M128 291Q190 266 256 291T385 289V315H128Z" fill="{c1}" opacity=".72"/>{decor}<ellipse cx="256" cy="528" rx="107" ry="25" fill="#130f2c" opacity=".22"/></g>
<path d="{body}" fill="url(#glass)" stroke="#b8d5e6" stroke-opacity=".78" stroke-width="7"/>
<path d="M193 213Q162 303 177 410" fill="none" stroke="#ffffff" stroke-width="15" stroke-linecap="round" opacity=".38"/><path d="M204 195L191 229" stroke="#ffffff" stroke-width="7" stroke-linecap="round" opacity=".65"/><path d="M330 266Q349 361 327 444" fill="none" stroke="#d8f5ff" stroke-width="5" stroke-linecap="round" opacity=".26"/>
<path d="M172 467Q256 506 340 467" fill="none" stroke="url(#gold)" stroke-width="9"/><path d="M184 487Q256 522 328 487" fill="none" stroke="#ffe9a2" stroke-opacity=".55" stroke-width="3"/>
<path d="M172 315Q134 327 151 369Q161 390 177 373M340 315Q378 327 361 369Q351 390 335 373" fill="none" stroke="url(#gold)" stroke-width="8"/>
<path d="M191 172Q256 190 321 172L315 143Q256 158 197 143Z" fill="url(#gold)" stroke="#51334a" stroke-width="5"/>
<rect x="207" y="65" width="98" height="32" rx="10" fill="url(#gold)" stroke="#51334a" stroke-width="6"/>{stopper}
<path d="M225 117H287" stroke="#fff4c2" stroke-width="4" opacity=".65"/>'''
        emit("potions", name, 512, 600, defs, content)


# ---------------------------------------------------------------------------
# Клиенты: авторские векторные персонажи
# ---------------------------------------------------------------------------
def face(skin: str, hair: str, eyes: str = "#35263e") -> str:
    return f'''<ellipse cx="256" cy="218" rx="83" ry="94" fill="{skin}" stroke="{OUTLINE}" stroke-width="7"/>
<path d="M177 210Q169 111 253 105Q345 111 337 214Q319 166 284 154Q231 187 177 210Z" fill="{hair}" stroke="{OUTLINE}" stroke-width="7"/>
<path d="M202 213Q221 198 239 213" fill="none" stroke="{OUTLINE}" stroke-width="7" stroke-linecap="round"/><path d="M274 213Q293 198 312 213" fill="none" stroke="{OUTLINE}" stroke-width="7" stroke-linecap="round"/>
<ellipse cx="222" cy="224" rx="9" ry="13" fill="{eyes}"/><ellipse cx="293" cy="224" rx="9" ry="13" fill="{eyes}"/><circle cx="225" cy="219" r="3" fill="white"/><circle cx="296" cy="219" r="3" fill="white"/>
<path d="M242 267Q257 279 274 264" fill="none" stroke="#8f4653" stroke-width="6" stroke-linecap="round"/><ellipse cx="201" cy="253" rx="18" ry="9" fill="#ed8290" opacity=".25"/><ellipse cx="313" cy="253" rx="18" ry="9" fill="#ed8290" opacity=".25"/>'''


def client_defs(colors) -> str:
    return f'''<linearGradient id="robe" x1="0" y1="0" x2="1" y2="1"><stop stop-color="{colors[0]}"/><stop offset=".55" stop-color="{colors[1]}"/><stop offset="1" stop-color="{colors[2]}"/></linearGradient><linearGradient id="metal"><stop stop-color="#fff0a3"/><stop offset=".45" stop-color="#c68a3d"/><stop offset=".7" stop-color="#ffe29a"/><stop offset="1" stop-color="#8a512c"/></linearGradient><linearGradient id="shine" x1="0" y1="0" x2="0" y2="1"><stop stop-color="#ffffff" stop-opacity=".6"/><stop offset="1" stop-color="#ffffff" stop-opacity="0"/></linearGradient>'''


def make_clients() -> None:
    # Гоблин
    body = '''<ellipse cx="256" cy="585" rx="134" ry="19" fill="#171426" opacity=".25"/>
<path d="M180 324Q121 370 127 491L174 480L155 566Q250 606 354 563L335 476L385 490Q386 372 329 326Z" fill="url(#robe)" stroke="#251d35" stroke-width="8"/>
<path d="M213 317L256 363L300 317L318 536Q257 563 195 536Z" fill="#d4b47b" stroke="#251d35" stroke-width="6"/>
<path d="M219 349L255 387L295 348" fill="none" stroke="#f1d8a4" stroke-width="8"/>
<path d="M166 185L79 153L116 244L184 250M328 185L425 151L390 245L329 252" fill="#78a864" stroke="#251d35" stroke-width="8" stroke-linejoin="round"/>
<path d="M126 180L103 174L129 217M383 180L405 172L380 217" fill="#c3ce81" opacity=".65"/>''' + face("#8fbc72", "#493544") + '''<path d="M174 402Q126 426 143 480" fill="none" stroke="#8fbc72" stroke-width="28" stroke-linecap="round"/>
<circle cx="141" cy="486" r="28" fill="url(#metal)" stroke="#6d442d" stroke-width="6"/><path d="M141 468V504M125 486H157" stroke="#fff0a0" stroke-width="4" opacity=".7"/>
<path d="M332 426Q385 451 353 533L300 526L303 449Z" fill="#6d4037" stroke="#251d35" stroke-width="7"/><path d="M304 457L351 467" stroke="#e0aa60" stroke-width="6"/>
<path d="M179 540L161 587H226L235 553M327 540L347 587H283L277 554" fill="#4a3b42" stroke="#251d35" stroke-width="8"/>''' + stars([(105,318,9,.8),(398,291,7,.65)])
    emit("clients", "goblin_merchant", 512, 640, client_defs(("#9b4961","#66334f","#382a48")), body)

    # Фея
    body = '''<ellipse cx="256" cy="575" rx="109" ry="16" fill="#b98ee8" opacity=".18"/>
<path d="M199 233Q91 113 67 225Q61 340 192 363Q99 362 114 449Q172 482 220 351Z" fill="#b8c9ff" opacity=".48" stroke="#e5d8ff" stroke-width="6"/>
<path d="M312 233Q420 109 447 225Q454 340 320 363Q414 361 397 449Q340 482 291 351Z" fill="#e2b6ff" opacity=".45" stroke="#f2d9ff" stroke-width="6"/>
<path d="M103 220L181 308M410 217L330 306M130 403L192 348M382 401L322 348" stroke="#fff4ff" stroke-width="4" opacity=".52"/>
<path d="M210 312Q159 384 154 519Q256 572 359 519Q348 390 301 312Z" fill="url(#robe)" stroke="#251d35" stroke-width="7"/>
<path d="M206 339Q256 388 307 339L324 458Q256 490 187 457Z" fill="#f0b6d7" opacity=".48"/>
<path d="M179 486L150 551L218 531L256 570L292 530L361 551L333 484" fill="url(#robe)" stroke="#251d35" stroke-width="7"/>''' + face("#f1c9b7", "#69466f", "#5b3675") + '''<path d="M182 157Q256 96 331 158" fill="none" stroke="url(#metal)" stroke-width="8"/><path d="M256 114L268 139L256 155L244 139Z" fill="#bcf5ff" stroke="#745386" stroke-width="4"/>
<path d="M188 360Q136 373 143 422" fill="none" stroke="#f1c9b7" stroke-width="20" stroke-linecap="round"/><path d="M324 359Q379 337 394 295" fill="none" stroke="#f1c9b7" stroke-width="20" stroke-linecap="round"/>
<path d="M181 318Q256 345 331 318" fill="none" stroke="url(#metal)" stroke-width="10"/>''' + stars([(93,121,13,.8),(411,129,10,.8),(385,486,11,.75),(129,507,8,.8),(356,250,6,.8)], "#fff0bd")
    emit("clients", "starlight_fairy", 512, 640, client_defs(("#df8ec6","#8a62bb","#4a3c87")), body)

    # Голем
    body = '''<ellipse cx="256" cy="588" rx="151" ry="20" fill="#171426" opacity=".28"/>
<path d="M159 326Q100 347 83 454L137 476L162 429L149 548L207 572H306L365 548L350 426L379 477L429 454Q411 347 352 326Z" fill="url(#robe)" stroke="#29283a" stroke-width="10" stroke-linejoin="round"/>
<path d="M202 352L186 524L235 550M307 351L328 522L279 550" fill="none" stroke="#a3a194" stroke-width="7" opacity=".5"/>
<path d="M159 198L183 124L256 95L333 129L356 210L329 305L255 334L181 302Z" fill="#858d86" stroke="#29283a" stroke-width="10"/>
<path d="M185 151L256 121L324 151L305 182L211 183Z" fill="#aeb2a1" opacity=".55"/>
<path d="M196 217L237 207L232 242L194 244ZM277 207L320 217L320 244L282 242Z" fill="#29283a"/><path d="M204 221L229 218" stroke="#ffd36e" stroke-width="10" stroke-linecap="round"/><path d="M288 218L312 222" stroke="#ffd36e" stroke-width="10" stroke-linecap="round"/>
<path d="M220 277Q257 293 294 274" fill="none" stroke="#42444a" stroke-width="9" stroke-linecap="round"/>
<path d="M173 175L205 196L189 232M325 153L299 177L319 195M238 118L256 153L276 126M152 404L196 422L174 460M337 363L311 400L343 417" fill="none" stroke="#525c5b" stroke-width="6"/>
<path d="M158 328Q256 362 353 328L337 378Q256 402 172 374Z" fill="#7b4a68" stroke="#29283a" stroke-width="7"/><path d="M327 370L359 467L320 474L291 382" fill="#9b5b78" stroke="#29283a" stroke-width="6"/>
<path d="M152 135Q181 99 215 109L203 131L225 137L195 151L176 143L163 163Z" fill="#628657"/><path d="M309 304Q334 279 351 293L344 316L326 324Z" fill="#6d965e"/>
<path d="M121 398L93 424L112 455L143 443Z" fill="#77d6df" stroke="#d4ffff" stroke-width="4"/><path d="M373 473L397 494L381 526L351 509Z" fill="#75bddd" stroke="#d4ffff" stroke-width="4"/>
<path d="M184 546L172 589H238L243 557M327 546L339 589H274L270 557" fill="#676f70" stroke="#29283a" stroke-width="9"/>'''
    emit("clients", "moss_golem", 512, 640, client_defs(("#a5aa98","#747f7b","#4f5c60")), body)

    # Ведьма
    body = '''<ellipse cx="256" cy="589" rx="130" ry="18" fill="#171426" opacity=".25"/>
<path d="M183 318Q116 394 117 567Q252 613 394 563Q383 390 326 317L288 353L218 350Z" fill="url(#robe)" stroke="#251d35" stroke-width="8"/>
<path d="M210 347Q256 399 305 347L329 552Q256 578 183 550Z" fill="#3b315f" opacity=".7"/>
<path d="M170 396L353 540M339 396L166 539" stroke="#a38ac6" stroke-width="3" opacity=".3"/>
<path d="M186 183Q152 225 176 324L209 301L203 226M324 183Q362 227 334 324L305 299L310 224" fill="#d7d1dd" stroke="#251d35" stroke-width="7"/>''' + face("#e7bdad", "#c8c4d5", "#52345f") + '''<path d="M129 164Q244 112 384 163Q399 184 365 194Q245 213 131 190Q102 180 129 164Z" fill="#513766" stroke="#251d35" stroke-width="8"/>
<path d="M177 158Q196 57 282 28Q262 84 325 158Z" fill="url(#robe)" stroke="#251d35" stroke-width="8"/><path d="M203 131Q247 143 300 128" fill="none" stroke="url(#metal)" stroke-width="10"/>
<path d="M164 335Q256 380 347 335" fill="none" stroke="url(#metal)" stroke-width="11"/><path d="M256 343L270 371L256 393L242 371Z" fill="#a6e6e1" stroke="#554463" stroke-width="5"/>
<path d="M328 391Q385 397 386 353" fill="none" stroke="#e7bdad" stroke-width="22" stroke-linecap="round"/><path d="M380 354L419 297" stroke="#d8b466" stroke-width="7"/><ellipse cx="423" cy="290" rx="15" ry="22" fill="none" stroke="#e9cc85" stroke-width="6" transform="rotate(35 423 290)"/>''' + stars([(166,444,10,.75),(327,477,8,.8),(220,511,6,.7),(293,92,8,.8)], "#f7d994")
    emit("clients", "celestial_witch", 512, 640, client_defs(("#75519a","#483564","#292844")), body)

    # Слизень
    body = '''<ellipse cx="256" cy="584" rx="151" ry="21" fill="#46c7ad" opacity=".18"/>
<circle cx="105" cy="465" r="22" fill="#70d9bd" opacity=".5" stroke="#285164" stroke-width="5"/>
<circle cx="405" cy="432" r="14" fill="#a0edd2" opacity=".55" stroke="#285164" stroke-width="4"/>
<path d="M252 113Q226 66 263 42Q298 70 275 113Z" fill="#9cebcc" stroke="#285164" stroke-width="7"/>
<path d="M256 105Q165 108 132 214Q108 286 109 385Q70 424 94 474Q112 503 151 490Q143 548 194 559Q227 565 246 542Q273 584 311 559Q356 568 367 521Q414 529 424 487Q434 451 401 421Q411 319 385 225Q351 108 256 105Z" fill="url(#robe)" stroke="#285164" stroke-width="9" stroke-linejoin="round"/>
<path d="M251 126Q181 136 154 224Q133 287 139 359" fill="none" stroke="#ddfff0" stroke-width="19" opacity=".42" stroke-linecap="round"/>
<path d="M165 181Q197 141 226 141" fill="none" stroke="#f2fff7" stroke-width="8" opacity=".7" stroke-linecap="round"/>
<path d="M137 428Q186 469 237 450Q292 430 352 468Q374 483 402 470Q391 518 353 506Q329 553 297 529Q266 559 239 526Q202 553 173 514Q137 522 122 486Z" fill="#238b83" opacity=".3"/>
<ellipse cx="205" cy="286" rx="20" ry="30" fill="#26344e"/><ellipse cx="308" cy="286" rx="20" ry="30" fill="#26344e"/>
<ellipse cx="211" cy="275" rx="7" ry="10" fill="#f4fff8"/><ellipse cx="314" cy="275" rx="7" ry="10" fill="#f4fff8"/><circle cx="198" cy="299" r="4" fill="#8ee6cf"/><circle cx="301" cy="299" r="4" fill="#8ee6cf"/>
<path d="M217 346Q256 376 296 344Q291 402 255 405Q221 400 217 346Z" fill="#31505c" stroke="#285164" stroke-width="5"/>
<path d="M235 385Q255 365 278 385Q257 404 235 385Z" fill="#ef9aa5"/>
<ellipse cx="166" cy="337" rx="25" ry="12" fill="#b1f0c9" opacity=".5"/><ellipse cx="345" cy="337" rx="25" ry="12" fill="#b1f0c9" opacity=".5"/>
<path d="M237 429L197 406Q174 430 199 456L238 446L256 466L274 446L314 456Q337 430 314 406L275 429L256 416Z" fill="#725289" stroke="#3b3658" stroke-width="6"/>
<circle cx="256" cy="439" r="15" fill="url(#metal)" stroke="#55435c" stroke-width="4"/>
<path d="M359 350Q414 345 415 390" fill="none" stroke="#75d8b9" stroke-width="25" stroke-linecap="round"/>
<path d="M382 315H444L434 393Q412 411 391 393Z" fill="#d9f5ef" opacity=".45" stroke="#e6fff8" stroke-width="6"/>
<path d="M390 358H437L432 389Q412 402 394 388Z" fill="#9a6bc2" opacity=".8"/><ellipse cx="413" cy="315" rx="32" ry="9" fill="#efffff" opacity=".55" stroke="#e6fff8" stroke-width="5"/>
<circle cx="190" cy="213" r="13" fill="#dffff0" opacity=".28"/><circle cx="337" cy="197" r="20" fill="#dffff0" opacity=".2"/><circle cx="344" cy="467" r="10" fill="#dffff0" opacity=".25"/>''' + stars([(104,270,9,.65),(409,241,11,.7),(337,112,7,.65)], "#dffff0")
    emit("clients", "mint_slime", 512, 640, client_defs(("#b8f5d7","#62cfad","#248985")), body)

    # Кицунэ
    body = '''<ellipse cx="256" cy="587" rx="142" ry="18" fill="#171426" opacity=".23"/>
<path d="M215 445Q88 535 68 402Q59 315 140 334Q69 255 130 214Q202 240 217 376Z" fill="#d8814f" stroke="#35253a" stroke-width="8"/><path d="M130 214Q85 251 140 334Q100 323 81 358Q83 281 122 278Q96 236 130 214Z" fill="#fff0d3"/>
<path d="M294 439Q423 538 448 400Q458 310 375 334Q448 250 383 209Q313 240 294 376Z" fill="#c86743" stroke="#35253a" stroke-width="8"/><path d="M383 209Q431 250 375 334Q418 318 433 359Q426 277 391 277Q415 232 383 209Z" fill="#fff0d3"/>
<path d="M260 462Q179 581 129 493Q92 424 161 400Q190 390 221 411Z" fill="#eaa168" stroke="#35253a" stroke-width="7"/><path d="M129 493Q106 445 161 400Q136 451 181 509Z" fill="#fff0d3"/>
<path d="M191 317Q139 395 158 554Q250 592 358 550Q373 402 319 317Z" fill="url(#robe)" stroke="#35253a" stroke-width="8"/>
<path d="M221 329L256 375L293 329L320 546Q257 569 190 543Z" fill="#e9d7b5" opacity=".88"/>
<path d="M190 405Q256 432 337 402" fill="none" stroke="url(#metal)" stroke-width="13"/>
<path d="M187 169L177 65L234 123M324 169L337 63L278 123" fill="#d97e50" stroke="#35253a" stroke-width="8" stroke-linejoin="round"/><path d="M192 125L190 91L217 124M320 124L326 91L299 124" fill="#613c4c"/>''' + face("#f0c7aa", "#bd633f", "#8c542c") + '''<path d="M190 239L218 247M323 239L296 247" stroke="#b85c4b" stroke-width="5" stroke-linecap="round"/>
<path d="M178 359Q124 388 143 442M333 359Q381 375 375 420" fill="none" stroke="#f0c7aa" stroke-width="21" stroke-linecap="round"/>
<path d="M363 413L398 379" stroke="#e8bb6b" stroke-width="7"/><path d="M397 379L408 353L421 378L410 397Z" fill="#8ce0cf" stroke="#55435c" stroke-width="4"/>''' + stars([(111,173,8,.8),(413,170,9,.8),(403,476,7,.75)], "#ffd890")
    emit("clients", "ember_kitsune", 512, 640, client_defs(("#b75650","#743b51","#30334e")), body)


# ---------------------------------------------------------------------------
# Фоны меню
# ---------------------------------------------------------------------------
def mini_bottle(x, y, color, scale=1.0):
    return f'<g transform="translate({x} {y}) scale({scale})"><path d="M-8-35H8V-20Q27-4 23 22Q20 39 0 40Q-20 39-23 22Q-27-4-8-20Z" fill="{color}" stroke="#241d31" stroke-width="3"/><path d="M-14 7Q0 0 15 7V25Q0 36-15 24Z" fill="{color}"/><path d="M-12-10Q-20 4-15 16" fill="none" stroke="white" stroke-width="3" opacity=".45"/><rect x="-10" y="-40" width="20" height="8" rx="2" fill="#d9aa5c"/></g>'


def menu_defs() -> str:
    return '''<linearGradient id="bg" x1="0" y1="0" x2="0" y2="1"><stop stop-color="#17172d"/><stop offset=".55" stop-color="#30213a"/><stop offset="1" stop-color="#171420"/></linearGradient><linearGradient id="wood" x1="0" y1="0" x2="0" y2="1"><stop stop-color="#93613f"/><stop offset=".18" stop-color="#5f3a32"/><stop offset="1" stop-color="#2b2028"/></linearGradient><linearGradient id="night" x1="0" y1="0" x2="0" y2="1"><stop stop-color="#172b50"/><stop offset="1" stop-color="#695478"/></linearGradient><radialGradient id="vignette"><stop offset=".45" stop-color="#000" stop-opacity="0"/><stop offset="1" stop-color="#070611" stop-opacity=".75"/></radialGradient><radialGradient id="lamp"><stop stop-color="#ffd77c" stop-opacity=".35"/><stop offset="1" stop-color="#ffd77c" stop-opacity="0"/></radialGradient>'''


def make_menus() -> None:
    shelf = ""
    for row, y in enumerate((285, 455)):
        shelf += f'<rect x="55" y="{y}" width="365" height="23" rx="6" fill="url(#wood)" stroke="#291d28" stroke-width="5"/>'
        for i, color in enumerate(("#b84c51","#4ca8b8","#8d5db5","#65a76c","#d39c4c","#517ac1")):
            shelf += mini_bottle(95+i*56, y-41, color, .62 + (i%2)*.1)
    stars_bg = "".join(f'<circle cx="{x}" cy="{y}" r="{r}" fill="#ffe8b0" opacity="{o}"/>' for x,y,r,o in [(680,160,2,.7),(733,225,3,.8),(880,145,2,.65),(934,265,2,.8),(835,336,2,.6),(650,340,2,.7)])
    body = '''<rect width="1600" height="900" fill="url(#bg)"/>
<path d="M0 95H1600M0 655H1600" stroke="#8b5f53" stroke-width="9" opacity=".35"/>
<path d="M455 0V680M1135 0V680" stroke="#211929" stroke-width="28"/><path d="M470 0V680M1120 0V680" stroke="#74503e" stroke-width="4" opacity=".5"/>
<path d="M560 500V260Q560 62 800 62Q1040 62 1040 260V500Z" fill="#171522" stroke="#a37852" stroke-width="18"/>
<path d="M590 480V265Q590 94 800 94Q1010 94 1010 265V480Z" fill="url(#night)" stroke="#392d43" stroke-width="8"/>
<path d="M800 96V480M592 302H1008" stroke="#43354d" stroke-width="12"/>
<circle cx="870" cy="205" r="75" fill="#ffedb5" opacity=".9"/><circle cx="904" cy="176" r="73" fill="#243451"/>''' + stars_bg + '''
<path d="M591 420Q695 362 794 419T1010 402V480H591Z" fill="#27263f"/><path d="M591 450Q724 397 830 454T1010 439V480H591Z" fill="#1b2034"/>
<rect x="35" y="130" width="405" height="505" rx="20" fill="#201824" stroke="#694536" stroke-width="12"/>''' + shelf + '''
<path d="M1290 0V140M800 0V96M1290 140L1170 235M1290 140L1410 235M1290 140V260" fill="none" stroke="#b58a4c" stroke-width="9"/>
<path d="M1140 232H1200V250H1140ZM1260 257H1320V275H1260ZM1380 232H1440V250H1380Z" fill="url(#wood)" stroke="#d3a454" stroke-width="5"/>
<path d="M1170 228Q1149 193 1170 171Q1192 194 1170 228M1290 253Q1267 214 1290 188Q1314 216 1290 253M1410 228Q1389 193 1410 171Q1432 194 1410 228" fill="#ffd66f"/>
<circle cx="1170" cy="206" r="105" fill="url(#lamp)"/><circle cx="1290" cy="222" r="120" fill="url(#lamp)"/><circle cx="1410" cy="206" r="105" fill="url(#lamp)"/>
<path d="M0 693Q800 645 1600 693V900H0Z" fill="url(#wood)" stroke="#261a23" stroke-width="12"/>
<path d="M0 722Q800 675 1600 722" fill="none" stroke="#d29a5f" stroke-width="8" opacity=".55"/>
<path d="M80 782Q410 755 705 785M865 785Q1220 752 1515 781M260 850Q620 820 985 850" fill="none" stroke="#3e292a" stroke-width="6" opacity=".65"/>
<path d="M1180 620Q1180 542 1260 542H1395Q1470 542 1470 620V704H1180Z" fill="#292433" stroke="#a57c4c" stroke-width="9"/><ellipse cx="1325" cy="551" rx="130" ry="30" fill="#161927" stroke="#d1a25e" stroke-width="8"/><ellipse cx="1325" cy="551" rx="104" ry="18" fill="#7652a4"/><path d="M1235 548Q1310 524 1408 550" fill="none" stroke="#a68de0" stroke-width="5" opacity=".7"/>
<circle cx="1325" cy="500" r="110" fill="url(#lamp)" opacity=".45"/>
<rect width="1600" height="900" fill="url(#vignette)"/>'''
    emit("menus", "main_tavern", 1600, 900, menu_defs(), body)

    # Алхимический стол / магазин и книга
    bottles = "".join(mini_bottle(160+i*105, 310+(i%2)*18, c, .9) for i,c in enumerate(("#b64d73","#599fc5","#8e61bb","#60ac84","#d1954e")))
    body = '''<rect width="1600" height="900" fill="url(#bg)"/>
<path d="M0 120H1600V605H0Z" fill="#292133"/><path d="M70 140V600M440 140V600M1170 140V600M1515 140V600" stroke="#483347" stroke-width="12"/>
<rect x="75" y="355" width="660" height="28" rx="8" fill="url(#wood)" stroke="#271d29" stroke-width="6"/>''' + bottles + '''
<path d="M1180 130V520M1455 130V520M1160 175H1475M1160 350H1475M1160 520H1475" stroke="#6d4a3b" stroke-width="18"/>
<path d="M1195 195H1440V330H1195ZM1195 375H1440V500H1195Z" fill="#1c1826"/>
''' + "".join(mini_bottle(1230+i*65, 312, c, .65) for i,c in enumerate(("#4b9a93","#a75b83","#d3974f","#667fc0"))) + '''
<ellipse cx="800" cy="705" rx="570" ry="260" fill="url(#lamp)" opacity=".5"/>
<path d="M0 650Q800 570 1600 650V900H0Z" fill="url(#wood)" stroke="#241a23" stroke-width="12"/>
<path d="M400 675Q592 604 798 679V858Q600 792 400 850Z" fill="#d8c295" stroke="#594238" stroke-width="8"/><path d="M798 679Q1005 604 1200 675V850Q997 792 798 858Z" fill="#ead5a6" stroke="#594238" stroke-width="8"/>
<path d="M798 679V858" stroke="#8b6c4b" stroke-width="7"/>
<path d="M449 704Q592 660 749 700M449 735Q593 694 749 731M449 766Q581 733 700 756M849 701Q1000 660 1150 702M849 733Q990 694 1147 735M899 765Q1005 735 1114 759" fill="none" stroke="#937557" stroke-width="5" opacity=".55"/>
<path d="M521 792L557 753L596 793L557 824Z" fill="none" stroke="#8f6683" stroke-width="6"/><circle cx="1030" cy="785" r="41" fill="none" stroke="#9a7560" stroke-width="5"/><path d="M1002 797L1030 749L1059 797Z" fill="none" stroke="#9a7560" stroke-width="5"/>
<path d="M285 630V750M1300 617V746" stroke="#d9b575" stroke-width="16"/><path d="M285 625Q249 576 285 539Q321 576 285 625M1300 612Q1264 563 1300 526Q1336 563 1300 612" fill="#ffdc7d"/><circle cx="285" cy="578" r="120" fill="url(#lamp)"/><circle cx="1300" cy="565" r="120" fill="url(#lamp)"/>
<path d="M162 688L318 839M1440 676L1280 848" stroke="#241b27" stroke-width="16" opacity=".4"/>
<rect width="1600" height="900" fill="url(#vignette)"/>'''
    emit("menus", "alchemy_study", 1600, 900, menu_defs(), body)


# ---------------------------------------------------------------------------
# UI
# ---------------------------------------------------------------------------
def ui_defs() -> str:
    return '''<linearGradient id="gold" x1="0" y1="0" x2="1" y2="1"><stop stop-color="#fff0ae"/><stop offset=".25" stop-color="#b77b36"/><stop offset=".5" stop-color="#f2ce7b"/><stop offset=".78" stop-color="#8e562d"/><stop offset="1" stop-color="#eac477"/></linearGradient><linearGradient id="purple" x1="0" y1="0" x2="0" y2="1"><stop stop-color="#735b9d"/><stop offset="1" stop-color="#3a2b58"/></linearGradient><linearGradient id="green" x1="0" y1="0" x2="0" y2="1"><stop stop-color="#638b72"/><stop offset="1" stop-color="#304d42"/></linearGradient><linearGradient id="blue" x1="0" y1="0" x2="0" y2="1"><stop stop-color="#527d98"/><stop offset="1" stop-color="#293d58"/></linearGradient><linearGradient id="panel" x1="0" y1="0" x2="1" y2="1"><stop stop-color="#3f3159"/><stop offset=".55" stop-color="#281f3b"/><stop offset="1" stop-color="#1b192c"/></linearGradient>'''


def ui_button(x, y, color, hover=False) -> str:
    lift = -5 if hover else 0
    y += lift
    glow = f'<rect x="{x-9}" y="{y-9}" width="498" height="133" rx="34" fill="none" stroke="#e9bd62" stroke-width="12" opacity=".16"/>' if hover else ""
    return glow + f'''<rect x="{x}" y="{y+9}" width="480" height="116" rx="28" fill="#100e1b" opacity=".75"/>
<rect x="{x}" y="{y}" width="480" height="116" rx="28" fill="url(#gold)" stroke="#241a2d" stroke-width="4"/>
<rect x="{x+6}" y="{y+6}" width="468" height="104" rx="23" fill="url(#{color})" stroke="#fff0b0" stroke-opacity=".22" stroke-width="2"/>
<path d="M{x+30} {y+17}H{x+450}" stroke="#ffffff" stroke-width="3" opacity=".13" stroke-linecap="round"/>
<circle cx="{x+59}" cy="{y+58}" r="34" fill="#191526" opacity=".45" stroke="#e9bd62" stroke-width="3"/>
<path d="M{x+59} {y+38}L{x+65} {y+52}L{x+80} {y+58}L{x+65} {y+64}L{x+59} {y+79}L{x+53} {y+64}L{x+38} {y+58}L{x+53} {y+52}Z" fill="#f5d783"/>
<path d="M{x+113} {y+48}H{x+366}M{x+113} {y+72}H{x+315}" stroke="#f5ead5" stroke-width="10" opacity=".22" stroke-linecap="round"/>
<path d="M{x+413} {y+45}L{x+430} {y+58}L{x+413} {y+71}" fill="none" stroke="#f5d783" stroke-width="6" stroke-linecap="round" stroke-linejoin="round" opacity="{'.95' if hover else '.45'}"/>'''


def make_ui() -> None:
    body = ""
    for row,color in enumerate(("purple","green","blue")):
        body += ui_button(55, 55+row*190, color, False)
        body += ui_button(665, 55+row*190, color, True)
    emit("ui", "buttons", 1200, 650, ui_defs(), body)

    def panel(x,y,w,h):
        return f'''<rect x="{x+10}" y="{y+14}" width="{w}" height="{h}" rx="34" fill="#0c0b16" opacity=".55"/>
<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="34" fill="url(#gold)" stroke="#171221" stroke-width="5"/>
<rect x="{x+7}" y="{y+7}" width="{w-14}" height="{h-14}" rx="28" fill="url(#panel)" stroke="#ffe5a0" stroke-opacity=".28" stroke-width="2"/>
<rect x="{x+22}" y="{y+22}" width="{w-44}" height="{h-44}" rx="20" fill="none" stroke="#a77c52" stroke-width="2" opacity=".48"/>
<path d="M{x+35} {y+74}V{y+35}H{x+75}M{x+w-75} {y+35}H{x+w-35}V{y+74}M{x+35} {y+h-74}V{y+h-35}H{x+75}M{x+w-75} {y+h-35}H{x+w-35}V{y+h-74}" fill="none" stroke="#e9bd62" stroke-width="5" stroke-linecap="round"/>
<path d="M{x+w/2-60} {y+36}Q{x+w/2} {y+14} {x+w/2+60} {y+36}" fill="none" stroke="#e9bd62" stroke-width="4"/><path d="M{x+w/2} {y+20}L{x+w/2+9} {y+34}L{x+w/2} {y+48}L{x+w/2-9} {y+34}Z" fill="#f5d98c"/>'''
    body = panel(35,40,735,680) + panel(820,155,335,430)
    body += '''<path d="M110 155H690M110 585H690" stroke="#b69567" stroke-width="2" opacity=".2"/><circle cx="988" cy="365" r="78" fill="#191526" stroke="#a77c52" stroke-width="3" opacity=".55"/><path d="M988 302L1004 348L1052 365L1004 382L988 428L972 382L924 365L972 348Z" fill="#b38be0" opacity=".45"/>'''
    emit("ui", "panels", 1200, 760, ui_defs(), body)


# ---------------------------------------------------------------------------
# Эффекты
# ---------------------------------------------------------------------------
def effect_defs() -> str:
    return '''<radialGradient id="goldGlow"><stop stop-color="#fff7c7" stop-opacity=".9"/><stop offset=".35" stop-color="#ffd261" stop-opacity=".5"/><stop offset="1" stop-color="#ffb43c" stop-opacity="0"/></radialGradient><radialGradient id="violetGlow"><stop stop-color="#f4d8ff" stop-opacity=".85"/><stop offset=".4" stop-color="#a871ed" stop-opacity=".45"/><stop offset="1" stop-color="#6337bb" stop-opacity="0"/></radialGradient><radialGradient id="blueGlow"><stop stop-color="#e2ffff" stop-opacity=".85"/><stop offset=".4" stop-color="#68d8ef" stop-opacity=".45"/><stop offset="1" stop-color="#398ed7" stop-opacity="0"/></radialGradient><linearGradient id="fire" x1="0" y1="0" x2="0" y2="1"><stop stop-color="#fff0a0"/><stop offset=".45" stop-color="#ff9e40"/><stop offset="1" stop-color="#b62f54"/></linearGradient>'''


def make_effects() -> None:
    # Шесть отдельных эффектов на прозрачном листе.
    body = '''<circle cx="200" cy="170" r="145" fill="url(#violetGlow)"/><ellipse cx="200" cy="170" rx="116" ry="49" fill="none" stroke="#d4a0ff" stroke-width="8" opacity=".8" transform="rotate(-20 200 170)"/><ellipse cx="200" cy="170" rx="88" ry="35" fill="none" stroke="#8ce4ef" stroke-width="5" opacity=".75" transform="rotate(35 200 170)"/>''' + stars([(116,120,16,.9),(278,91,12,.8),(305,224,18,.85),(153,255,9,.75)], "#f3d4ff")
    body += '''<circle cx="600" cy="170" r="150" fill="url(#goldGlow)"/>''' + stars([(600,80,30,.95),(510,155,22,.85),(676,141,19,.85),(641,243,15,.8),(552,251,12,.75)], "#ffe68f")
    body += '''<circle cx="1000" cy="170" r="140" fill="url(#blueGlow)"/><path d="M1000 57L1092 91L1080 195Q1063 248 1000 280Q937 248 920 195L908 91Z" fill="#5ecddd" opacity=".18" stroke="#b9f5ff" stroke-width="8"/><path d="M1000 80L1065 103L1056 183Q1044 221 1000 247Q956 221 944 183L935 103Z" fill="none" stroke="#e0ffff" stroke-width="4" opacity=".65"/>'''
    body += '''<circle cx="200" cy="480" r="135" fill="url(#violetGlow)"/><circle cx="200" cy="480" r="93" fill="none" stroke="#c798ff" stroke-width="5"/><path d="M200 380L221 439L282 417L249 470L301 504L238 506L240 569L200 521L160 569L162 506L99 504L151 470L118 417L179 439Z" fill="none" stroke="#e6c5ff" stroke-width="5" opacity=".8"/>'''
    body += '''<path d="M430 546Q534 342 746 426" fill="none" stroke="#62d7e7" stroke-width="25" opacity=".12" stroke-linecap="round"/><path d="M440 542Q550 367 737 430" fill="none" stroke="#a9f6ff" stroke-width="7" opacity=".75" stroke-linecap="round"/>''' + stars([(485,475,13,.8),(585,410,18,.9),(705,414,11,.85)], "#dfffff")
    body += '''<circle cx="1000" cy="480" r="140" fill="url(#goldGlow)"/><path d="M942 548Q922 500 956 463Q927 414 975 384Q961 430 1000 437Q1034 409 1014 371Q1085 417 1054 474Q1092 515 1047 552Z" fill="url(#fire)" opacity=".9"/><path d="M974 541Q962 506 993 480Q1020 505 1017 541Z" fill="#fff3b0"/>'''
    emit("effects", "magic_effects", 1200, 650, effect_defs(), body)

    body = '''<circle cx="200" cy="170" r="145" fill="url(#goldGlow)"/><path d="M200 51L225 120L282 72L268 143L346 133L282 177L343 219L268 207L286 280L228 229L203 297L179 229L119 277L137 207L59 216L120 174L61 132L137 143L119 70L177 120Z" fill="url(#fire)" opacity=".86"/><circle cx="200" cy="170" r="44" fill="#fff1ad" opacity=".85"/>'''
    # Пузыри и пар
    for x,y,r in [(535,238,30),(579,183,24),(624,119,17),(650,227,13),(515,133,15),(569,83,10)]:
        body += f'<circle cx="{x}" cy="{y}" r="{r}" fill="#8ee7e4" opacity=".16" stroke="#d8ffff" stroke-width="4"/><circle cx="{x-r*.3}" cy="{y-r*.3}" r="{r*.18}" fill="white" opacity=".65"/>'
    body += '''<path d="M934 255Q875 207 938 163Q1000 122 950 72M1001 256Q947 210 1011 170Q1070 130 1023 84M1062 259Q1014 219 1070 179Q1115 143 1080 108" fill="none" stroke="#d9d4ef" stroke-width="21" opacity=".45" stroke-linecap="round"/>'''
    # Монеты
    for x,y,r in [(112,484,35),(187,434,40),(267,495,33),(204,549,28)]:
        body += f'<circle cx="{x}" cy="{y}" r="{r+12}" fill="url(#goldGlow)"/><circle cx="{x}" cy="{y}" r="{r}" fill="#dca847" stroke="#ffe69a" stroke-width="6"/><circle cx="{x}" cy="{y}" r="{r-9}" fill="none" stroke="#9a642e" stroke-width="3"/><path d="M{x} {y-r*.55}V{y+r*.55}M{x-r*.25} {y-r*.3}Q{x} {y-r*.55} {x+r*.28} {y-r*.25}M{x-r*.28} {y+r*.25}Q{x} {y+r*.55} {x+r*.25} {y+r*.3}" fill="none" stroke="#fff0a0" stroke-width="4"/>'
    # Сердечки и успех
    body += '''<circle cx="600" cy="485" r="145" fill="url(#violetGlow)"/><path d="M600 552Q484 482 514 421Q548 370 600 429Q652 370 686 421Q716 482 600 552Z" fill="#ef7da9" stroke="#ffd0e0" stroke-width="6"/><path d="M548 430Q565 410 582 432" fill="none" stroke="white" stroke-width="8" opacity=".45" stroke-linecap="round"/>''' + stars([(485,365,13,.8),(700,390,16,.85),(715,536,11,.75)], "#ffd5e5")
    # Мороз
    body += '''<circle cx="1000" cy="480" r="145" fill="url(#blueGlow)"/>'''
    for angle in range(0,180,30):
        body += f'<g transform="rotate({angle} 1000 480)"><path d="M1000 372V588M942 400L1058 560M942 560L1058 400" stroke="#c9f8ff" stroke-width="7" stroke-linecap="round"/><path d="M1000 407L982 425M1000 407L1018 425M1000 553L982 535M1000 553L1018 535" stroke="#c9f8ff" stroke-width="6"/></g>'
    body += '<circle cx="1000" cy="480" r="28" fill="#e7ffff" opacity=".85"/>'
    emit("effects", "brewing_effects", 1200, 650, effect_defs(), body)


if __name__ == "__main__":
    random.seed(21)
    make_potions()
    make_clients()
    make_menus()
    make_ui()
    make_effects()
    print("Создано 18 SVG и 18 PNG в assets/preview_v2")
