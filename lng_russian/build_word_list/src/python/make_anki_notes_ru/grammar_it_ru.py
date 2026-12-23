"""Traduzioni italiane scritte a mano per le parole grammaticali e gli avverbi più frequenti.

Chiave (parte del discorso, parola) -> traduzione. Per le preposizioni e alcune altre parole
CONSTRUCTIONS dà i casi retti, una riga per costruzione. Da rivedere a campione.
"""

_PREP = {
    "в": ("in, a", "+ prepositivo (stato: in, a)\n+ accusativo (moto: in, verso)"),
    "на": ("su, a, in", "+ prepositivo (stato: su, a)\n+ accusativo (moto: su, verso)"),
    "с": ("con; da", "+ strumentale (con)\n+ genitivo (da, giù da; da quando)"),
    "по": ("per, lungo, secondo", "+ dativo (lungo, per, secondo)\n+ accusativo (fino a)\n+ prepositivo (dopo)"),
    "к": ("verso, da (qualcuno), per", "+ dativo"),
    "из": ("da (dall'interno di), di", "+ genitivo"),
    "у": ("presso, da; avere (у меня есть)", "+ genitivo"),
    "за": ("dietro, oltre; per; entro", "+ strumentale (stato: dietro; a prendere)\n+ accusativo (moto: dietro; per, in cambio di)"),
    "от": ("da (allontanamento, origine)", "+ genitivo"),
    "о": ("di, su (argomento)", "+ prepositivo (di, su)\n+ accusativo (contro)"),
    "для": ("per (destinazione, scopo)", "+ genitivo"),
    "до": ("fino a; prima di", "+ genitivo"),
    "при": ("presso; durante; in presenza di", "+ prepositivo"),
    "под": ("sotto", "+ strumentale (stato)\n+ accusativo (moto; verso, circa)"),
    "после": ("dopo", "+ genitivo"),
    "без": ("senza", "+ genitivo"),
    "через": ("attraverso; tra, fra (tempo)", "+ accusativo"),
    "об": ("di, su (argomento); contro", "+ prepositivo (di, su)\n+ accusativo (contro)"),
    "перед": ("davanti a; prima di", "+ strumentale"),
    "между": ("tra, fra", "+ strumentale"),
    "над": ("sopra", "+ strumentale"),
    "про": ("di, su (colloquiale)", "+ accusativo"),
    "кроме": ("tranne; oltre a", "+ genitivo"),
    "среди": ("tra, in mezzo a", "+ genitivo"),
    "из-за": ("da dietro; a causa di", "+ genitivo"),
    "против": ("contro; di fronte a", "+ genitivo"),
    "около": ("vicino a; circa", "+ genitivo"),
    "вместо": ("invece di", "+ genitivo"),
    "вокруг": ("intorno a", "+ genitivo"),
    "прежде": ("prima di", "+ genitivo"),
    "возле": ("accanto a", "+ genitivo"),
    "сквозь": ("attraverso", "+ accusativo"),
    "ради": ("per, per amore di", "+ genitivo"),
    "благодаря": ("grazie a", "+ dativo"),
    "согласно": ("secondo, in conformità a", "+ dativo"),
    "из-под": ("da sotto", "+ genitivo"),
    "вроде": ("tipo, simile a", "+ genitivo"),
    "спустя": ("dopo (un certo tempo)", "+ accusativo"),
    "мимо": ("oltre, davanti a (passando)", "+ genitivo"),
    "вдоль": ("lungo", "+ genitivo"),
    "помимо": ("oltre a; a parte", "+ genitivo"),
    "внутри": ("dentro", "+ genitivo"),
    "насчёт": ("riguardo a", "+ genitivo"),
    "вне": ("fuori da", "+ genitivo"),
    "включая": ("compreso, incluso", "+ accusativo"),
    "путём": ("mediante", "+ genitivo"),
    "посреди": ("in mezzo a", "+ genitivo"),
    "вопреки": ("nonostante, contrariamente a", "+ dativo"),
    "свыше": ("oltre, più di", "+ genitivo"),
    "вследствие": ("in seguito a", "+ genitivo"),
    "напротив": ("di fronte a", "+ genitivo"),
    "посредством": ("per mezzo di", "+ genitivo"),
    "поверх": ("al di sopra di", "+ genitivo"),
}


def _table(text):
    return dict(line.split("=", 1) for line in text.strip().splitlines())


_CONJ = _table("""
и=e; anche
что=che (congiunzione)
а=e invece, ma
но=ma, però
как=come
или=o, oppure
если=se
когда=quando
чтобы=affinché, per; che (+ congiuntivo)
то=allora (correlativo di если)
да=ma; e
чем=che, di (nei paragoni); anziché
хотя=sebbene, anche se
ни=né
пока=finché, mentre
ведь=infatti, dopotutto
поскольку=poiché, dato che
словно=come se, come
либо=o, oppure
причём=e per di più
будто=come se; pare che
ибо=poiché (letterario)
ли=se (interrogativa indiretta)
хоть=anche se
же=invece, ma
раз=dato che, se (colloquiale)
итак=dunque, allora
точно=come se
пусть=anche se
""")

_PART = _table("""
не=non
же=appunto, proprio; ma (enfatico)
бы=(particella del condizionale)
вот=ecco
ли=(particella interrogativa); se
ни=neanche, nemmeno
да=sì
нет=no; non c'è
всё-таки=tuttavia, comunque
пусть=che (+ congiuntivo), lascia che
хоть=almeno; magari
вроде=sembra, pare
давай=dai; facciamo
мол=dice che, a suo dire
неужели=possibile che...?, davvero?
давайте=su, facciamo (plurale o formale)
де=dice che (colloquiale)
себе=(sottolinea un'azione disinvolta): intanto, per conto proprio
угодно=qualsiasi, -unque (кто угодно: chiunque)
было=stava per (azione non compiuta)
пускай=che (+ congiuntivo), lascia che
""")

_PRON = _table("""
я=io
он=egli, lui; esso
это=questo, ciò
она=ella, lei; essa
они=essi, loro
мы=noi
который=che, il quale; quale
то=quello, ciò
свой=il proprio
что=che cosa
ты=tu
все=tutti
вы=voi; Lei
его=suo (di lui)
себя=sé, se stesso
сам=stesso, da sé
наш=nostro
мой=mio
кто=chi
её=suo (di lei)
их=loro (possessivo)
самый=proprio, stesso; il più (superlativo)
ничто=niente, nulla
каждый=ogni, ciascuno
какой-то=un certo, un qualche
что-то=qualcosa
никто=nessuno
ваш=vostro; Suo
некоторый=qualche, certo, alcuno
оно=esso
никакой=nessuno (aggettivo), alcuno
твой=tuo
кто-то=qualcuno
какой-нибудь=un qualche, uno qualsiasi
что-нибудь=qualcosa, qualunque cosa
многое=molte cose
некий=un certo
нечто=qualcosa
многие=molti
чей=di chi; il cui
кто-нибудь=qualcuno, chiunque
какой-либо=un qualsiasi
таков=tale, siffatto
чего=perché, a che scopo (colloquiale)
каков=quale, come
кое-что=qualcosa (ben preciso)
чей-то=di qualcuno
где-нибудь=da qualche parte
что-либо=qualcosa, checchessia
""")

_DET = _table("""
этот=questo
весь=tutto, intero
тот=quello
такой=tale, siffatto, così
другой=altro, diverso
какой=quale, che
любой=qualsiasi, qualunque
всякий=ogni, qualsiasi
иной=altro, diverso
таковой=tale
такой-то=tale dei tali, tale
""")

_ADV = _table("""
так=così
только=solo, soltanto
ещё=ancora
как=come
уже=già
очень=molto
даже=persino, perfino
где=dove
там=là, lì
потом=poi, dopo
сейчас=adesso, ora
тут=qui; a questo punto
нет=no
теперь=ora, adesso
тоже=anche
тогда=allora
здесь=qui
потому=perciò, per questo
более=più
просто=semplicemente
конечно=certo, naturalmente
всегда=sempre
также=anche, inoltre
лишь=solo, soltanto
именно=proprio, appunto
почему=perché (interrogativo)
вдруг=all'improvviso
почти=quasi
сразу=subito
хорошо=bene
сегодня=oggi
совсем=del tutto, affatto
всё=sempre, continuamente; tutto il tempo
поэтому=perciò, quindi
вообще=in generale; affatto
больше=più, di più
вместе=insieme
никогда=mai
например=per esempio
куда=dove (moto a luogo)
уж=già; davvero (enfatico)
опять=di nuovo
снова=di nuovo
особенно=specialmente
рядом=accanto, vicino
назад=indietro; fa (tempo)
совершенно=completamente
давно=da molto tempo, tempo fa
действительно=davvero, effettivamente
наконец=finalmente, infine
часто=spesso
быстро=velocemente
как-то=in qualche modo; una volta
долго=a lungo
иногда=a volte
чуть=un poco, appena
зачем=perché, a che scopo
затем=poi, quindi
слишком=troppo
вполне=del tutto, pienamente
впрочем=del resto, comunque
наверное=probabilmente
пока=per ora
достаточно=abbastanza
менее=meno
туда=là (moto a luogo)
кстати=a proposito
сначала=dapprima, all'inizio
довольно=piuttosto, abbastanza
всего=in tutto; solo
однажды=una volta, un giorno
домой=a casa (moto)
скоро=presto, tra poco
наиболее=il più, maggiormente
обычно=di solito
разве=forse che?, davvero?
далеко=lontano
трудно=difficilmente, è difficile
возможно=forse, è possibile
точно=esattamente, precisamente
весьма=assai, alquanto
легко=facilmente, leggermente
впервые=per la prima volta
видно=evidentemente, si vede
откуда=da dove
немного=un po'
практически=praticamente
необходимо=è necessario
сюда=qua (moto a luogo)
вовсе=affatto
рано=presto, di buon'ora
несмотря=nonostante (несмотря на)
сильно=fortemente, molto
столь=così, tanto
дома=a casa (stato)
никак=in nessun modo
завтра=domani
видимо=a quanto pare
мало=poco
одновременно=contemporaneamente
тихо=piano, in silenzio
почему-то=chissà perché
где-то=da qualche parte
недавно=di recente
вновь=nuovamente
прямо=diritto; direttamente
вперёд=avanti
вчера=ieri
полностью=completamente
плохо=male
""")

_NUM = _table("""
два=due
три=tre
один=uno; solo
пять=cinque
оба=entrambi, tutti e due
четыре=quattro
десять=dieci
двадцать=venti
шесть=sei
сто=cento
тридцать=trenta
семь=sette
двое=due (in gruppo)
сорок=quaranta
восемь=otto
пятьдесят=cinquanta
полтора=uno e mezzo
трое=tre (in gruppo)
пятнадцать=quindici
девять=nove
двенадцать=dodici
двести=duecento
шестьдесят=sessanta
триста=trecento
семьдесят=settanta
одиннадцать=undici
четверо=quattro (in gruppo)
восемьдесят=ottanta
""")

_INTJ = _table("""
ах=ah!
ой=oh!, ahi!
увы=ahimè
ага=aha; sì (colloquiale)
ох=oh!, uff!
эх=eh!, ahimè
угу=mm-hm (sì)
эй=ehi!
э=ehi; ehm
""")

GRAMMAR_IT = {}
for pos, table in (("conj", _CONJ), ("part", _PART), ("pron", _PRON), ("det", _DET), ("adv", _ADV),
                   ("num", _NUM), ("intj", _INTJ)):
    GRAMMAR_IT.update({(pos, word): tr for word, tr in table.items()})
CONSTRUCTIONS = {}
for word, (tr, constr) in _PREP.items():
    GRAMMAR_IT[("prep", word)] = tr
    CONSTRUCTIONS[("prep", word)] = constr
