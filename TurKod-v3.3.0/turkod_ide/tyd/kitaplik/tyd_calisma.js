// TYD çalışma kitaplığı (JavaScript). TYD'den JavaScript'e çevrilen kod bunu kullanır
// (turkod dışa_aktar --dil javascript; turkod_ide/tyd/js_uretici.py).
//
// Anlamı Python (turkod_ide/tyd/calisma.py) ve Dart (tyd_oynatici/lib/yorumlayici.dart)
// hedefleriyle aynıdır: tek sayı türü, 7 / 2 = 3.5, tam değerler .0 olmadan, listeler
// 1'den sayılır, ı/İ kuralı.

export class TydHata extends Error {
  constructor(mesaj) {
    super(mesaj);
    this.name = "TydHata";
  }
}

/** Derlenmiş komutlarda "bu girdi verilmedi" işareti (varsayılan değer için). */
export const YOK = Symbol("tydYok");

/** yazdır'ın çıktısı (değiştirilebilir). */
export const ayar = { cikti: (s) => console.log(s) };

class Yerlesik {
  constructor(ad, enAz, enCok, f) {
    Object.assign(this, { ad, enAz, enCok, f });
  }
}

const y = (ad, enAz, enCok, f) => new Yerlesik(ad, enAz, enCok, f);

// ------------------------------------------------------------------ değerler
export const kucuk = (s) => s.replaceAll("I", "ı").replaceAll("İ", "i").toLowerCase();
export const buyuk = (s) => s.replaceAll("i", "İ").replaceAll("ı", "I").toUpperCase();

function g12(x) {
  // Python'daki "%.12g" ile aynı biçim.
  let s = x.toPrecision(12);
  if (s.includes("e")) {
    let [m, e] = s.split("e");
    if (m.includes(".")) m = m.replace(/\.?0+$/, "");
    const n = parseInt(e, 10);
    return `${m}e${n < 0 ? "-" : "+"}${String(Math.abs(n)).padStart(2, "0")}`;
  }
  if (s.includes(".")) s = s.replace(/\.?0+$/, "");
  return s;
}

export function yaziya(x) {
  if (x === true) return "doğru";
  if (x === false) return "yanlış";
  if (x === null || x === undefined) return "yok";
  if (typeof x === "number") {
    if (!Number.isFinite(x)) return "tanımsız";
    if (Number.isInteger(x) && Math.abs(x) < 1e15) return String(x);
    return g12(x);
  }
  if (Array.isArray(x)) {
    return "liste(" + x.map(icYazi).join(", ") + ")";
  }
  if (x instanceof Map) {
    return "sözlük(" + [...x.entries()].map(([k, v]) => `${icYazi(k)}: ${icYazi(v)}`).join(", ") + ")";
  }
  if (x instanceof TydKayit) {
    return x.tur.ad + "(" + x.tur.alanlar.map(([a]) => `${a}: ${icYazi(x.d.get(a))}`).join(", ") + ")";
  }
  if (x instanceof Yerlesik) return `komut ${x.ad}`;
  if (typeof x === "function") return "komut";
  return String(x);
}

const icYazi = (e) => (typeof e === "string" ? `"${e}"` : yaziya(e));

/** "Merhaba {ad}": parçalar yazıya çevrilip birleştirilir. */
export const bicim = (parcalar) => parcalar.map(yaziya).join("");

export function esit(a, b) {
  if (a instanceof KopruNesne) a = a.n;
  if (b instanceof KopruNesne) b = b.n;
  if (Array.isArray(a) && Array.isArray(b)) {
    return a.length === b.length && a.every((e, i) => esit(e, b[i]));
  }
  if (a instanceof Map && b instanceof Map) {
    if (a.size !== b.size) return false;
    for (const [k, v] of a) {
      if (!b.has(k) || !esit(v, b.get(k))) return false;
    }
    return true;
  }
  if (a instanceof TydKayit && b instanceof TydKayit) {
    return a.tur === b.tur && a.tur.alanlar.every(([k]) => esit(a.d.get(k), b.d.get(k)));
  }
  return a === b;
}

// ------------------------------------------------------------------ sözlük
function anahtarDenetle(k) {
  if (typeof k !== "string" && typeof k !== "number") {
    throw new TydHata(`Sözlüğün anahtarı yazı ya da sayı olmalı; burada ${turAdi(k)} var.`);
  }
  return k;
}

/** sözlük("Ece": 90, "Ali": 75): [anahtar, değer, anahtar, değer ...] → Map (sıra korunur). */
export function sozluk(ogeler) {
  const s = new Map();
  for (let i = 0; i < ogeler.length; i += 2) s.set(anahtarDenetle(ogeler[i]), ogeler[i + 1]);
  return s;
}

// ------------------------------------------------------------------ kendi türler
/** tür Ad: → tanım. alanlar: [[ad, varsayılan işlevi ya da null]], komutlar: {ad: (bu, ...) => ...}. */
export class TydTur {
  constructor(ad, alanlar, komutlar) {
    Object.assign(this, { ad, alanlar, komutlar });
  }

  toString() {
    return `tür ${this.ad}`;
  }
}

/** Türden kurulan nesne: alanlar sıralı bir Map'te. */
export class TydKayit {
  constructor(tur, d) {
    Object.assign(this, { tur, d });
  }

  toString() {
    return yaziya(this);
  }
}

export const tur = (ad, alanlar, komutlar) => new TydTur(ad, alanlar, komutlar);

/** Tür kurucusu: alanlar sırayla (arg) ya da adıyla (adli) verilir. */
export function kur(t, arg, adli = {}) {
  const adlar = t.alanlar.map(([a]) => a);
  if (arg.length > adlar.length) {
    throw new TydHata(`"${t.ad}" en çok ${adlar.length} değer alıyor, burada ${arg.length} verildi.`);
  }
  const degerler = new Map(arg.map((v, i) => [adlar[i], v]));
  for (const [a, v] of Object.entries(adli)) {
    if (!adlar.includes(a)) throw new TydHata(`"${t.ad}" türünde "${a}" diye bir alan yok.`);
    if (degerler.has(a)) throw new TydHata(`"${a}" girdisi iki kez verildi.`);
    degerler.set(a, v);
  }
  const d = new Map();
  for (const [a, varsayilan] of t.alanlar) {
    if (degerler.has(a)) d.set(a, degerler.get(a));
    else if (varsayilan !== null) d.set(a, varsayilan());
    else throw new TydHata(`"${t.ad}" için "${a}" girdisi verilmedi.`);
  }
  return new TydKayit(t, d);
}

/** Paketten çağrı: k.Öğrenci("Ece", 90) ya da k.Öğrenci("Ece", { puan: 90 }). */
export function kurDisari(t, a) {
  const son = a.length ? a[a.length - 1] : undefined;
  if (son !== null && typeof son === "object" && Object.getPrototypeOf(son) === Object.prototype) {
    return disari(kur(t, a.slice(0, -1), son));
  }
  return disari(kur(t, a));
}

/** Paketten dışarı verilen tür nesnesi: alanları ve komutları JavaScript'te doğrudan
 * kullanılır (n.x, n.x = 5, n.toplam()). Kitaplığa geri verilince yine TydKayit'tir. */
export function disari(v) {
  if (!(v instanceof TydKayit)) return v;
  return new Proxy(v, {
    get(h, ad, alici) {
      if (typeof ad !== "string" || ad in h) return Reflect.get(h, ad, alici);
      if (h.d.has(ad)) return disari(h.d.get(ad));
      const k = h.tur.komutlar[ad];
      return k ? (...a) => disari(k(h, ...a)) : undefined;
    },
    set(h, ad, deger, alici) {
      if (typeof ad === "string" && h.d.has(ad)) {
        h.d.set(ad, deger);
        return true;
      }
      return Reflect.set(h, ad, deger, alici);
    },
  });
}

/** olmazsa bloğundaki "hata": olan yanlışın Türkçe iletisi. */
export function hataMetni(h) {
  if (h instanceof RangeError && /call stack/i.test(h.message)) {
    return "Komutlar birbirini durmadan çağırıyor; bir yerde durmalı.";
  }
  if (h instanceof Error) return h.message || h.name;
  return yaziya(h);
}

export function turAdi(x) {
  if (typeof x === "boolean") return "doğru/yanlış";
  if (typeof x === "number") return "sayı";
  if (typeof x === "string") return "yazı";
  if (Array.isArray(x)) return "liste";
  if (x instanceof Map) return "sözlük";
  if (x instanceof TydKayit) return x.tur.ad;
  if (x === null || x === undefined) return "yok";
  return "komut";
}

// ------------------------------------------------------------------ işlemler
export const yazdir = (degerler) => ayar.cikti(degerler.map(yaziya).join(" "));

export function kosul(v) {
  if (typeof v !== "boolean") throw new TydHata(`Koşul doğru ya da yanlış olmalı; burada ${turAdi(v)} var.`);
  return v;
}

export function eksi(v) {
  if (typeof v !== "number") throw new TydHata(`${turAdi(v)} eksi yapılamaz.`);
  return -v;
}

export function degil(v) {
  if (typeof v !== "boolean") throw new TydHata("değil yalnızca doğru/yanlış ile kullanılır.");
  return !v;
}

export function kez(n) {
  if (typeof n !== "number") throw new TydHata("Tekrar sayısı bir sayı olmalı.");
  return Math.max(0, Math.trunc(n));
}

export function gez(l) {
  if (Array.isArray(l)) return [...l];
  if (l instanceof Map) return [...l.keys()];
  if (typeof l === "string") return [...l];
  throw new TydHata(`Bir ${turAdi(l)} içinde gezilemez; liste ya da yazı olmalı.`);
}

const karsilastir = (a, b) => (a < b ? -1 : a > b ? 1 : 0);

export function islem(op, a, b) {
  switch (op) {
    case "=":
      return esit(a, b);
    case "<>":
      return !esit(a, b);
    case "<":
    case ">":
    case "<=":
    case ">=": {
      if (!((typeof a === "number" && typeof b === "number") || (typeof a === "string" && typeof b === "string"))) {
        throw new TydHata(`${turAdi(a)} ile ${turAdi(b)} karşılaştırılamaz.`);
      }
      const c = karsilastir(a, b);
      return op === "<" ? c < 0 : op === ">" ? c > 0 : op === "<=" ? c <= 0 : c >= 0;
    }
    case "+":
      if (typeof a === "string" || typeof b === "string") return yaziya(a) + yaziya(b);
      if (Array.isArray(a) && Array.isArray(b)) return [...a, ...b];
      if (typeof a === "boolean" || typeof b === "boolean") {
        throw new TydHata("doğru/yanlış değerleriyle toplama yapılamaz.");
      }
      if (typeof a === "number" && typeof b === "number") return a + b;
      throw new TydHata(`${turAdi(a)} ile ${turAdi(b)} arasında toplama yapamam.`);
  }
  if (typeof a !== "number" || typeof b !== "number") {
    const adlar = { "-": "çıkarma", "*": "çarpma", "/": "bölme", "%": "kalan" };
    throw new TydHata(`${turAdi(a)} ile ${turAdi(b)} arasında ${adlar[op]} yapamam.`);
  }
  switch (op) {
    case "-":
      return a - b;
    case "*":
      return a * b;
    case "/":
      if (b === 0) throw new TydHata("Sıfıra bölünemez.");
      return a / b;
    case "%":
      if (b === 0) throw new TydHata("Sıfıra bölünemez.");
      return ((a % b) + b) % b;       // Python ve Dart gibi: sonuç bölenin işaretini alır
  }
  throw new TydHata(`Bilinmeyen işlem: ${op}`);
}

function beklenen(enAz, enCok) {
  if (enAz === enCok) return `${enAz}`;
  if (enCok === null) return `en az ${enAz}`;
  return `${enAz} ile ${enCok} arası`;
}

/** Paketten çağrıda adlı girdiler: son girdi düz bir nesneyse ve anahtarlarının hepsi bu komutun
 * girdi adlarıysa ({ sınır: 30 } ya da { sinir: 30 }) adlı girdi sayılır ve sıraya dizilir.
 * adlar: [[türkçe, ascii], ...]; zorunlu: verilmesi gereken ilk girdilerin sayısı. */
export function adliGirdiler(komut, a, adlar, zorunlu) {
  const son = a.length ? a[a.length - 1] : undefined;
  if (son === null || typeof son !== "object" || Object.getPrototypeOf(son) !== Object.prototype ||
      a.length - 1 >= adlar.length) {
    return a;
  }
  const sira = (k) => adlar.findIndex((x) => x.includes(k));
  const anahtarlar = Object.keys(son);
  if (!anahtarlar.length || anahtarlar.some((k) => sira(k) < a.length - 1)) return a;
  const dizi = a.slice(0, -1);
  for (const k of anahtarlar) {
    const i = sira(k);
    while (dizi.length <= i) dizi.push(YOK);
    dizi[i] = son[k];
  }
  for (let i = 0; i < Math.min(zorunlu, dizi.length); i++) {
    if (dizi[i] === YOK) throw new TydHata(`"${komut}" için "${adlar[i][0]}" girdisi verilmedi.`);
  }
  if (dizi.length < zorunlu) {
    throw new TydHata(`"${komut}" için "${adlar[dizi.length][0]}" girdisi verilmedi.`);
  }
  while (dizi.length && dizi[dizi.length - 1] === YOK) dizi.pop();
  return dizi;
}

/** Türün komutu: girdi adları ([[ad, ascii ad]]) ve en az girdi sayısı işleve iliştirilir. */
export function yontem(f, adlar, enAz) {
  return Object.assign(f, { adlar, enAz });
}

/** Çağrıda adıyla verilen girdileri (a.adli) yerlerine dizer. */
function adliSirala(komut, a, adlar, zorunlu) {
  const dizi = [...a];
  for (const [k, v] of Object.entries(a.adli || {})) {
    const i = adlar.findIndex((x) => x.includes(k));
    if (i < 0) throw new TydHata(`"${komut}" komutunda "${k}" diye bir girdi yok.`);
    if (i < a.length || (i < dizi.length && dizi[i] !== YOK)) {
      throw new TydHata(`"${k}" girdisi iki kez verildi.`);
    }
    while (dizi.length <= i) dizi.push(YOK);
    dizi[i] = v;
  }
  for (let i = 0; i < zorunlu; i++) {
    if (i >= dizi.length || dizi[i] === YOK) {
      throw new TydHata(`"${komut}" için "${adlar[i][0]}" girdisi verilmedi.`);
    }
  }
  while (dizi.length && dizi[dizi.length - 1] === YOK) dizi.pop();
  return dizi;
}

export function girdiSayisi(ad, enAz, enCok, n) {
  if (n < enAz || (enCok !== null && n > enCok)) {
    throw new TydHata(`"${ad}" ${beklenen(enAz, enCok)} girdi alıyor, burada ${n} verildi.`);
  }
}

const TURLER = {
  "sayı": (x) => typeof x === "number",
  "yazı": (x) => typeof x === "string",
  "mantık": (x) => typeof x === "boolean",
  "liste": (x) => Array.isArray(x),
};

/** Kitaplık dışarıdan çağrıldığında girdinin türünü denetler. */
export function turDenetle(komut, girdi, deger, tur) {
  if (TURLER[tur] && !TURLER[tur](deger)) {
    throw new TydHata(`"${komut}" komutunun "${girdi}" girdisi ${tur === "mantık" ? "doğru/yanlış" : tur} olmalı; `
      + `burada ${turAdi(deger)} var.`);
  }
}

/** Yerleşik komuta / yönteme adlı girdi: aralık(1, 9, adım: 2), sırala(göre: f). */
export function cagirAdli(hedef, arg, adli) {
  if (hedef instanceof Yerlesik) {
    girdiSayisi(hedef.ad, hedef.enAz, hedef.enCok, arg.length);
    const a = [...arg];
    a.adli = adli;
    return hedef.f(a);
  }
  throw new TydHata("Adlı girdiler JavaScript'te yalnızca kendi komutlarında kullanılabilir.");
}

/** Komut değer olarak verildiğinde (notlar.süz(geçti_mi)) onu bir öğeyle çağırır. */
const birle = (f, x) => cagir(f, [x]);

function parcaAraligi(n, bas, son) {
  const b = Math.trunc(sayi(bas, "parça"));
  const s = Math.trunc(sayi(son, "parça"));
  return [Math.max(b, 1) - 1, Math.max(Math.min(s, n), 0)];
}

function siraKarsilastir(p, q) {
  return typeof p === "number" && typeof q === "number"
    ? karsilastir(p, q) : karsilastir(yaziya(p), yaziya(q));
}

export function cagir(hedef, arg) {
  if (hedef instanceof Yerlesik) {
    girdiSayisi(hedef.ad, hedef.enAz, hedef.enCok, arg.length);
    return hedef.f(arg);
  }
  if (typeof hedef === "function") return hedef(...arg);
  if (hedef instanceof TydTur) return kur(hedef, arg);
  throw new TydHata("Bu bir komut değil; çağrılamaz.");
}

// ------------------------------------------------------------------ köprü
// Köprüdeki (`javascript paket` satırı) Türkçe adlar paketin kendi adlarına çevrilir; dönen
// nesne köprüde tanımlı bir türse o da sarılır. Köprüde olmayan adlar pakete olduğu gibi gider.
export class KopruNesne {
  constructor(n, uyeler, kopru, turAdi = "") {
    Object.assign(this, { n, uyeler, kopru, turAdi });
  }

  toString() {
    return String(this.n);
  }
}

/** import * as m from "paket" → köprü nesnesi (CommonJS paketlerinin default'una da bakılır). */
export const kopru = (n, ozet) => new KopruNesne(n, ozet.uyeler, ozet);

const kopruCoz = (x) => (x instanceof KopruNesne ? x.n : x);

function kopruYol(nesne, yol) {
  let ust = nesne;
  let d = nesne;
  yol.split(".").forEach((p, i) => {
    ust = d;
    let sonraki = d == null ? undefined : d[p];
    if (sonraki === undefined && i === 0 && d != null && d.default != null) {
      ust = d.default;
      sonraki = d.default[p];
    }
    d = sonraki;
  });
  return [ust, d];
}

function kopruDonus(d, tur, k) {
  if (d === undefined) return null;
  if (d !== null && k.turler[tur]) return new KopruNesne(d, k.turler[tur], k, tur);
  if (tur === "liste" && d !== null && typeof d[Symbol.iterator] === "function" && typeof d !== "string") {
    return [...d];
  }
  return d;
}

function kopruUye(nesne, ad) {
  const u = nesne.uyeler[ad];
  const [yabanci, cesit, , , tur] = u || [ad, null, null, null, "herhangi"];
  if (yabanci.endsWith(".new")) {                  // Sınıf.new: yeni nesne kurar (new Sınıf(...))
    const [, sinif] = kopruYol(nesne.n, yabanci.slice(0, -4));
    if (typeof sinif !== "function") throw new TydHata(`"${ad}" köprüde var ama pakette "${yabanci}" bulunamadı.`);
    return (...a) => kopruDonus(new sinif(...a.map(kopruCoz)), tur, nesne.kopru);
  }
  const [ust, d] = kopruYol(nesne.n, yabanci);
  if (d === undefined) {
    throw new TydHata(u ? `"${ad}" köprüde var ama pakette "${yabanci}" bulunamadı; paketin sürümü farklı olabilir.`
      : `"${ad}" diye bir şey bulamadım.`);
  }
  if (cesit === "komut" || (!u && typeof d === "function")) {
    if (typeof d !== "function") throw new TydHata(`"${ad}" pakette bir komut değil.`);
    const bekleyen = nesne.kopru.bekleyen;
    if (u && bekleyen && bekleyen.includes(nesne.turAdi ? `${nesne.turAdi}.${ad}` : ad)) {
      // eşzamansız komut (Promise): sonuç gelince çevrilir; çağıran await ile bekler
      return (...a) => Promise.resolve(d.apply(ust, a.map(kopruCoz))).then((v) => kopruDonus(v, tur, nesne.kopru));
    }
    return (...a) => kopruDonus(d.apply(ust, a.map(kopruCoz)), tur, nesne.kopru);
  }
  return kopruDonus(d, tur, nesne.kopru);
}

/** nesne.ad = deger (köprü özelliği). */
export function ata(nesne, ad, deger) {
  if (nesne instanceof TydKayit) {
    if (!nesne.d.has(ad)) throw new TydHata(`${nesne.tur.ad} türünde "${ad}" diye bir alan yok.`);
    nesne.d.set(ad, deger);
    return;
  }
  if (!(nesne instanceof KopruNesne)) throw new TydHata("Bu değer değiştirilemiyor.");
  const u = nesne.uyeler[ad];
  const yol = (u ? u[0] : ad).split(".");
  const [, hedef] = yol.length > 1 ? kopruYol(nesne.n, yol.slice(0, -1).join(".")) : [null, nesne.n];
  hedef[yol[yol.length - 1]] = kopruCoz(deger);
}

export function uye(nesne, ad) {
  if (nesne instanceof KopruNesne) return kopruUye(nesne, ad);
  if (nesne instanceof TydKayit) {
    if (nesne.d.has(ad)) return nesne.d.get(ad);
    const k = nesne.tur.komutlar[ad];
    if (k && k.adlar) {
      // Adlı girdi alabilsin: n.ekle(2, sefer: 3). Girdi sayısını adlar dizilince komut denetler.
      return y(ad, 0, k.adlar.length, (a) => k(nesne, ...adliSirala(ad, a, k.adlar, k.enAz)));
    }
    if (k) return (...a) => k(nesne, ...a);
    throw new TydHata(`${nesne.tur.ad} türünde "${ad}" diye bir şey yok.`);
  }
  if (nesne instanceof Map) {
    switch (ad) {
      case "al":
        return y(ad, 1, 2, (a) => {
          if (nesne.has(a[0])) return nesne.get(a[0]);
          if (a.length > 1) return a[1];
          throw new TydHata(`Sözlükte ${icYazi(a[0])} yok.`);
        });
      case "koy":
        return y(ad, 2, 2, (a) => { nesne.set(anahtarDenetle(a[0]), a[1]); return null; });
      case "içerir":
        return y(ad, 1, 1, (a) => nesne.has(a[0]));
      case "çıkar":
        return y(ad, 1, 1, (a) => {
          if (!nesne.has(a[0])) throw new TydHata(`Sözlükte ${icYazi(a[0])} yok; çıkarılamadı.`);
          nesne.delete(a[0]);
          return null;
        });
      case "anahtarlar":
        return y(ad, 0, 0, () => [...nesne.keys()]);
      case "değerler":
        return y(ad, 0, 0, () => [...nesne.values()]);
    }
    throw new TydHata(`sözlük türünde "${ad}" diye bir şey yok.`);
  }
  if (Array.isArray(nesne)) {
    switch (ad) {
      case "ekle":
        return y(ad, 1, 1, (a) => { nesne.push(a[0]); return null; });
      case "çıkar":
        return y(ad, 1, 1, (a) => {
          const i = nesne.findIndex((e) => esit(e, a[0]));
          if (i < 0) throw new TydHata(`${yaziya(a[0])} listede yok; çıkarılamadı.`);
          nesne.splice(i, 1);
          return null;
        });
      case "içerir":
        return y(ad, 1, 1, (a) => nesne.some((e) => esit(e, a[0])));
      case "sırala":
        return y(ad, 0, 0, (a) => {
          const gore = a.adli && a.adli["göre"];
          if (gore === undefined) {
            nesne.sort(siraKarsilastir);
          } else {
            const ciftler = nesne.map((x, i) => [birle(gore, x), i, x]);
            ciftler.sort((p, q) => siraKarsilastir(p[0], q[0]) || p[1] - q[1]);
            ciftler.forEach((c, i) => { nesne[i] = c[2]; });
          }
          return null;
        });
      case "süz":
        return y(ad, 1, 1, (a) => nesne.filter((x) => birle(a[0], x) === true));
      case "dönüştür":
        return y(ad, 1, 1, (a) => nesne.map((x) => birle(a[0], x)));
      case "bul":
        return y(ad, 1, 1, (a) => {
          for (const x of nesne) if (birle(a[0], x) === true) return x;
          return null;
        });
      case "parça":
        return y(ad, 2, 2, (a) => {
          const [i, j] = parcaAraligi(nesne.length, a[0], a[1]);
          return nesne.slice(i, j);
        });
      case "ilk":
      case "son":
        return y(ad, 0, 0, () => {
          if (nesne.length === 0) throw new TydHata(`Liste boş; ${ad} öğe yok.`);
          return ad === "ilk" ? nesne[0] : nesne[nesne.length - 1];
        });
      case "sıra":
        return y(ad, 1, 1, (a) => nesne.findIndex((e) => esit(e, a[0])) + 1);
      case "birleştir":
        return y(ad, 0, 1, (a) => nesne.map(yaziya).join(a.length ? yaziya(a[0]) : ""));
      case "ekle_başa":
        return y(ad, 1, 1, (a) => { nesne.unshift(a[0]); return null; });
      case "boş_mu":
        return y(ad, 0, 0, () => nesne.length === 0);
      case "ters":
        return y(ad, 0, 0, () => { nesne.reverse(); return null; });
      case "öğe":
        return y(ad, 1, 1, (a) => {
          const s = a[0];
          if (!Number.isInteger(s) || s < 1 || s > nesne.length) {
            throw new TydHata(`Listede ${yaziya(s)}. öğe yok, listede ${nesne.length} öğe var.`);
          }
          return nesne[s - 1];
        });
    }
    throw new TydHata(`liste türünde "${ad}" diye bir şey yok.`);
  }
  if (typeof nesne === "string") {
    switch (ad) {
      case "büyük":
        return y(ad, 0, 0, () => buyuk(nesne));
      case "küçük":
        return y(ad, 0, 0, () => kucuk(nesne));
      case "böl":
        return y(ad, 0, 1, (a) => (a.length === 0
          ? nesne.trim().split(/\s+/).filter((e) => e)
          : nesne.split(yaziya(a[0]))));
      case "içerir":
        return y(ad, 1, 1, (a) => nesne.includes(yaziya(a[0])));
      case "değiştir":
        return y(ad, 2, 2, (a) => nesne.replaceAll(yaziya(a[0]), yaziya(a[1])));
      case "kırp":
        return y(ad, 0, 0, () => nesne.trim());
      case "başlıyor_mu":
        return y(ad, 1, 1, (a) => nesne.startsWith(yaziya(a[0])));
      case "bitiyor_mu":
        return y(ad, 1, 1, (a) => nesne.endsWith(yaziya(a[0])));
      case "parça":
        return y(ad, 2, 2, (a) => {
          const h = [...nesne];
          const [i, j] = parcaAraligi(h.length, a[0], a[1]);
          return h.slice(i, j).join("");
        });
      case "tekrar":
        return y(ad, 1, 1, (a) => nesne.repeat(Math.max(0, Math.trunc(sayi(a[0], "tekrar")))));
      case "harfler":
        return y(ad, 0, 0, () => [...nesne]);
      case "boş_mu":
        return y(ad, 0, 0, () => nesne.length === 0);
    }
    throw new TydHata(`yazı türünde "${ad}" diye bir şey yok.`);
  }
  throw new TydHata(`"${ad}" diye bir şey bulamadım.`);
}

function sayi(x, ad) {
  if (typeof x === "number") return x;
  throw new TydHata(`"${ad}" bir sayı bekliyor; burada ${turAdi(x)} var.`);
}

function yarimCift(x) {
  // Python'un round() gibi: yarımlar çifte yuvarlanır.
  const t = Math.floor(x);
  const f = x - t;
  if (f > 0.5) return t + 1;
  if (f < 0.5) return t;
  return t % 2 === 0 ? t : t + 1;
}

function uc(a, daha) {
  const l = a.length === 1 && Array.isArray(a[0]) ? a[0] : a;
  if (l.length === 0) throw new TydHata("Boş listede en büyük/en küçük yok.");
  let en = l[0];
  for (const x of l.slice(1)) {
    if (!((typeof x === "number" && typeof en === "number") || (typeof x === "string" && typeof en === "string"))) {
      throw new TydHata(`${turAdi(x)} ile ${turAdi(en)} karşılaştırılamaz.`);
    }
    if (daha(karsilastir(x, en))) en = x;
  }
  return en;
}

export const yerlesikler = {
  "uzunluk": y("uzunluk", 1, 1, (a) => {
    const x = a[0];
    if (Array.isArray(x)) return x.length;
    if (x instanceof Map) return x.size;
    if (typeof x === "string") return [...x].length;
    throw new TydHata(`${turAdi(x)} türünün uzunluğu olmaz.`);
  }),
  "liste": y("liste", 0, null, (a) => [...a]),
  "sayıya": y("sayıya", 1, 1, (a) => {
    const x = a[0];
    if (typeof x === "number") return x;
    const m = yaziya(x).trim().replace(",", ".");
    const n = Number(m);
    if (m === "" || Number.isNaN(n)) throw new TydHata(`"${yaziya(x)}" bir sayıya çevrilemiyor.`);
    return n;
  }),
  "yazıya": y("yazıya", 1, 1, (a) => yaziya(a[0])),
  "girdi": y("girdi", 0, 1, () => {
    throw new TydHata("Kitaplıkta girdi kullanılamaz; bilgiyi komutun girdisi olarak verin.");
  }),
  "rastgele": y("rastgele", 2, 2, (a) => {
    const p = Math.trunc(sayi(a[0], "rastgele"));
    const q = Math.trunc(sayi(a[1], "rastgele"));
    return p + Math.floor(Math.random() * (q - p + 1));
  }),
  "aralık": y("aralık", 1, 2, (a) => {
    let p = 1;
    let q = Math.trunc(sayi(a[0], "aralık"));
    if (a.length === 2) {
      p = q;
      q = Math.trunc(sayi(a[1], "aralık"));
    }
    const adim = a.adli && a.adli["adım"] !== undefined ? Math.trunc(sayi(a.adli["adım"], "aralık")) : 1;
    if (adim === 0) throw new TydHata("aralık'ın adımı 0 olamaz.");
    const l = [];
    if (adim > 0) for (let i = p; i <= q; i += adim) l.push(i);
    else for (let i = p; i >= q; i += adim) l.push(i);
    return l;
  }),
  "yuvarla": y("yuvarla", 1, 2, (a) => {
    const x = sayi(a[0], "yuvarla");
    const b = a.length > 1 ? Math.trunc(sayi(a[1], "yuvarla")) : 0;
    if (b === 0) return yarimCift(x);
    const k = 10 ** b;
    return yarimCift(x * k) / k;
  }),
  "mutlak": y("mutlak", 1, 1, (a) => Math.abs(sayi(a[0], "mutlak"))),
  "en_büyük": y("en_büyük", 1, null, (a) => uc(a, (c) => c > 0)),
  "en_küçük": y("en_küçük", 1, null, (a) => uc(a, (c) => c < 0)),
  "toplam": y("toplam", 1, 1, (a) => {
    const l = a[0];
    if (!Array.isArray(l)) throw new TydHata("toplam bir liste bekliyor.");
    return l.reduce((t, x) => t + sayi(x, "toplam"), 0);
  }),
  "hata_ver": y("hata_ver", 1, 1, (a) => {
    throw new TydHata(yaziya(a[0]));
  }),
};
