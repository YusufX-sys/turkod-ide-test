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

// ------------------------------------------------------------------ sayılar
// Beş hedefte (Python calisma.py, Dart yorumlayici.dart, GDScript, burası) aynı kurallar geçerlidir:
// * Tam sayılar tam kalır. 2 üzeri 53'ten küçükleri number, büyükleri BigInt'tir. O sınırdan büyük
//   number her zaman ondalık (yaklaşık) sayıdır.
// * Ondalık sayılarda 12. basamaktan sonraki artık fark sayılmaz: 0.1 + 0.2 = 0.3. Çıkarmada
//   geriye yalnızca artık kalıyorsa sonuç 0'dır (0.3 - 0.1 - 0.2).
const SINIR = 2 ** 53;
const ARTIK = 5e-13; // |a - b| <= ARTIK * |a + b| (ve 0.001'den küçük): aynı sayı
const BSINIR = BigInt(SINIR);
const EN_BUYUK = 1n << 100000n; // yaklaşık 30 bin basamak: durmadan büyüyen sayı dondurmasın
const EKSI_EN_BUYUK = -EN_BUYUK;
const BUYUDU = "Sayı çok büyüdü: 30 bin basamaktan uzun sayılarla hesap yapamam.";
const SIGMADI = "Sayı çok büyük; hesaplanamadı.";

export const sayiMi = (x) => typeof x === "number" || typeof x === "bigint";

/** Tam sayı sonucu (BigInt): 2 üzeri 53'ten küçükse number, değilse BigInt. */
function tamSayi(x) {
  if (x < BSINIR && x > -BSINIR) return Number(x);
  if (x >= EN_BUYUK || x <= EKSI_EN_BUYUK) throw new TydHata(BUYUDU);
  return x;
}

/** Tam sayıysa (ya da 2.0 gibi tam değerliyse) BigInt hâli, değilse null. */
function tamDeger(x) {
  if (typeof x === "bigint") return x;
  return Number.isInteger(x) && x < SINIR && x > -SINIR ? BigInt(x) : null;
}

function ondalik(x) {
  if (typeof x === "number") return x;
  const d = Number(x);
  if (!Number.isFinite(d)) throw new TydHata(SIGMADI);
  return d;
}

function yakin(a, b) {
  const f = a - b;
  return f < 0.001 && f > -0.001 && Math.abs(f) <= ARTIK * Math.abs(a + b);
}

/** Sıra, adet ve aşağı/yukarı yuvarlama için: 7.999999999999999 → 8. */
function tamla(x) {
  if (typeof x !== "number" || Number.isInteger(x) || !(x < SINIR && x > -SINIR)) return x;
  const t = Math.floor(x + 0.5);
  return yakin(x, t) ? t : x;
}

/** Sıra, adet ... beklenen girdi (tam kısmı); çok büyük tam sayı sınırda kalır. */
function adet(x, ad) {
  const t = tamla(sayiYaDaBuyuk(x, ad));
  if (typeof t === "bigint") return t < 0n ? 1 - SINIR : SINIR - 1;
  return Math.trunc(t);
}

/** Tam bölünmeyen çok büyük son bölüm [sonuç, a, b]: aşağı_yuvarla(a / b) tam sayıyı bundan bulur. */
let sonBolum = null;

const bitSayisi = (x) => {
  const s = x.toString(16);
  return s.length * 4 - Math.clz32(parseInt(s[0], 16)) + 28;
};

/** Büyük tam sayıların ondalık bölümü (Python'daki gibi doğru yuvarlanır). */
function buyukBol(a, b) {
  const x = a < 0n ? -a : a;
  const z = b < 0n ? -b : b;
  const kay = 64 - (bitSayisi(x) - bitSayisi(z));
  if (kay < -1000) throw new TydHata(SIGMADI);
  const pay = kay > 0 ? x << BigInt(kay) : x;
  const payda = kay < 0 ? z << BigInt(-kay) : z;
  let q = pay / payda;
  if (q * payda !== pay) q |= 1n;
  const yari = Math.trunc(kay / 2);
  const d = Number(q) * 2 ** -yari * 2 ** (yari - kay);
  if (!Number.isFinite(d)) throw new TydHata(SIGMADI);
  return (a < 0n) !== (b < 0n) ? -d : d;
}

/** number ile sonucu tutulamayan (ya da BigInt'li) hesap. */
function buyukIslem(op, a, b) {
  const x = tamDeger(a);
  const z = tamDeger(b);
  const tam = x !== null && z !== null;
  switch (op) {
    case "+":
      return tam ? tamSayi(x + z) : ondalik(a) + ondalik(b);
    case "-":
      return tam ? tamSayi(x - z) : ondalik(a) - ondalik(b);
    case "*":
      return tam ? tamSayi(x * z) : ondalik(a) * ondalik(b);
    case "/": {
      if (!tam) return ondalik(a) / ondalik(b);
      if (x % z === 0n) return tamSayi(x / z);
      const r = buyukBol(x, z);
      if (r >= SINIR || r <= -SINIR) sonBolum = [r, x, z];
      return r;
    }
  }
  if (tam) {
    const k = x % z;
    return tamSayi(k !== 0n && (k < 0n) !== (z < 0n) ? k + z : k);
  }
  return kalan(ondalik(a), ondalik(b));
}

/** Kalan bölenin işaretini alır (Python'daki gibi); 0.3 % 0.1 = 0 (0.09999999999999998 değil). */
function kalan(a, b) {
  let k = a % b;
  if (k !== 0 && (k < 0) !== (b < 0)) k += b;
  if (Number.isInteger(a) && Number.isInteger(b) && Math.abs(a) < SINIR && Math.abs(b) < SINIR) return k;
  const pay = Math.min(1e-12 * Math.abs(a), 0.001);
  return Math.abs(k) < pay || Math.abs(b - k) < pay ? 0 : k;
}

/** Sözlük anahtarı: 0.1 + 0.2 ile 0.3 aynı anahtardır (13 basamağa yuvarlanır). */
function anahtar(k) {
  if (typeof k === "bigint") return tamSayi(k);
  if (typeof k !== "number" || !Number.isFinite(k)) return k;
  if (Number.isInteger(k)) return k < SINIR && k > -SINIR ? k : BigInt(k);
  const m = Math.abs(k);
  const kat = 10 ** Math.min(Math.max(12 - Math.floor(Math.log10(m)), 3), 300);
  const d = Math.floor(m * kat + 0.5) / kat;
  return k < 0 ? -d : d;
}

function g12(x) {
  // Python'daki "%.12g" ile aynı biçim.
  let s = x !== 0 && Math.abs(x) < 1e-4 ? x.toExponential(11) : x.toPrecision(12);
  if (s.endsWith("e-4")) return x < 0 ? "-0.0001" : "0.0001"; // 0.0000999999999999989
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
    if (Number.isInteger(x) && Math.abs(x) < 2 ** 53) return String(x);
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
  if (x instanceof Kayit) return x.toString();
  if (x instanceof Yerlesik) return `komut ${x.ad}`;
  if (typeof x === "function") return "komut";
  if (x instanceof KopruNesne) return yaziya(x.n);
  return typeof x === "object" ? nesneYazisi(x) : String(x);
}

// Köprüden gelen JavaScript nesnesi: internetten gelen kayıt gibi yazılır, kendi sınıfı varsa onun adıyla
// (calisma.py'deki Node aracısıyla aynı biçim). Kendini içeren nesne sonsuza kadar açılmaz.
const yazilan = [];
function nesneYazisi(x) {
  if (x instanceof Set || ArrayBuffer.isView(x) && !(x instanceof DataView)) return yaziya([...x]);
  const p = Object.getPrototypeOf(x);
  const duz = p === null || p === Object.prototype;
  if (!duz && !String(x).startsWith("[object ")) return String(x);
  if (yazilan.includes(x)) return "...";
  yazilan.push(x);
  try {
    const ad = duz ? "kayıt" : (x.constructor && x.constructor.name) || "kayıt";
    return ad + "(" + Object.entries(x).filter(([k, v]) => duz || typeof v !== "function" && !k.startsWith("_"))
      .map(([k, v]) => `${k}: ${icYazi(v)}`).join(", ") + ")";
  } finally {
    yazilan.pop();
  }
}

const icYazi = (e) => (typeof e === "string" ? `"${e}"` : yaziya(e));

/** "Merhaba {ad}": parçalar yazıya çevrilip birleştirilir. */
export const bicim = (parcalar) => parcalar.map(yaziya).join("");

export function esit(a, b) {
  if (typeof a === "number" && typeof b === "number") return a === b || yakin(a, b);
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
  if (a instanceof Kayit && b instanceof Kayit) {
    if (a.a.size !== b.a.size) return false;
    for (const [k, v] of a.a) {
      if (!b.a.has(k) || !esit(v, b.a.get(k))) return false;
    }
    return true;
  }
  if (typeof a === "bigint" || typeof b === "bigint") return sayiMi(a) && sayiMi(b) && a == b; // 5n == 5
  return a === b;
}

// ------------------------------------------------------------------ sözlük
function anahtarDenetle(k) {
  if (typeof k !== "string" && !sayiMi(k)) {
    throw new TydHata(`Sözlüğün anahtarı yazı ya da sayı olmalı; burada ${turAdi(k)} var.`);
  }
  return anahtar(k);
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
    return "Komutlar birbirini iç içe çok fazla çağırdı. Duracağı bir yer yoksa ekle; varsa aynı işi döngüyle yap.";
  }
  if (h instanceof TydHata) return h.message;
  if (h instanceof Error) {
    // JavaScript'in kendi (İngilizce) iletisi: Python ve Dart'taki gibi genel Türkçe ileti.
    const m = h.message || h.name;
    return /[çğıöşüÇĞİÖŞÜ]/.test(m) || /[.!?]\s*$/.test(m) ? m : `Beklenmedik bir sorun: ${m}`;
  }
  return yaziya(h);
}

export function turAdi(x) {
  if (typeof x === "boolean") return "doğru/yanlış";
  if (sayiMi(x)) return "sayı";
  if (typeof x === "string") return "yazı";
  if (Array.isArray(x)) return "liste";
  if (x instanceof Map) return "sözlük";
  if (x instanceof TydKayit) return x.tur.ad;
  if (x instanceof Kayit) return "kayıt";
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
  if (!sayiMi(v)) throw new TydHata(`${turAdi(v)} eksi yapılamaz.`);
  return -v;
}

export function degil(v) {
  if (typeof v !== "boolean") throw new TydHata("değil yalnızca doğru/yanlış ile kullanılır.");
  return !v;
}

export function kez(n) {
  if (!sayiMi(n)) throw new TydHata("Tekrar sayısı bir sayı olmalı.");
  return Math.max(0, adet(n, "tekrar"));
}

export function gez(l) {
  if (Array.isArray(l)) return [...l];
  if (l instanceof Map) return [...l.keys()];
  if (typeof l === "string") return [...l];
  throw new TydHata(l == null ? "Buradaki değer yok (boş); içinde gezilemez. Liste ya da yazı olmalı." : `Bir ${turAdi(l)} içinde gezilemez; liste ya da yazı olmalı.`);
}

// Yazılar Türk alfabesiyle sıralanır (a b c ç d ... ı i ...): Python, Dart ve Godot ile aynı.
const ALFABE = new Map([..."aâbcçdefgğhıiîjklmnoöpqrsştuüûvwxyz"].map((h, i) => [h, 1000 + i]));
const harfSirasi = (h) => ALFABE.get(h) ?? (h.codePointAt(0) < 128 ? h.codePointAt(0) : 0x20000 + h.codePointAt(0));

// Yazının harflerinin alfabedeki sıraları. sırala() sürerken her yazınınki bir kez hesaplanır.
let siraAnahtarlari = null;
function siraAnahtari(s) {
  let l = siraAnahtarlari?.get(s);
  if (!l) {
    l = [...kucuk(s)].map(harfSirasi);
    siraAnahtarlari?.set(s, l);
  }
  return l;
}

function karsilastir(a, b) {
  if (typeof a === "string" && typeof b === "string") {
    const x = siraAnahtari(a);
    const z = siraAnahtari(b);
    for (let i = 0; i < x.length && i < z.length; i++) if (x[i] !== z[i]) return x[i] - z[i];
    if (x.length !== z.length) return x.length - z.length;
  }
  return a < b ? -1 : a > b ? 1 : 0;
}

export function islem(op, a, b) {
  if (typeof a === "number" && typeof b === "number") {
    let r;
    switch (op) {
      case "+":
        r = a + b;
        if (r < 0.001 && r > -0.001) return Math.abs(r) <= ARTIK * Math.abs(a - b) ? 0 : r;
        break;
      case "-":
        r = a - b;
        if (r < 0.001 && r > -0.001) return Math.abs(r) <= ARTIK * Math.abs(a + b) ? 0 : r;
        break;
      case "*":
        r = a * b;
        break;
      case "/":
        if (b === 0) throw new TydHata("Sıfıra bölünemez.");
        r = a / b;
        break;
      case "%":
        if (b === 0) throw new TydHata("Sıfıra bölünemez.");
        return kalan(a, b);
      case "=":
        return a === b || yakin(a, b);
      case "<>":
        return a !== b && !yakin(a, b);
      case "<":
        return a < b && !yakin(a, b);
      case ">":
        return a > b && !yakin(a, b);
      case "<=":
        return a <= b || yakin(a, b);
      case ">=":
        return a >= b || yakin(a, b);
    }
    return r < SINIR && r > -SINIR ? r : buyukIslem(op, a, b);
  }
  switch (op) {
    case "=":
      return esit(a, b);
    case "<>":
      return !esit(a, b);
    case "<":
    case ">":
    case "<=":
    case ">=": {
      if (!((sayiMi(a) && sayiMi(b)) || (typeof a === "string" && typeof b === "string"))) {
        throw new TydHata(`${turAdi(a)} ile ${turAdi(b)} karşılaştırılamaz.`);
      }
      if (a !== a || b !== b) return false; // tanımsız sayı
      const c = karsilastir(a, b);
      return op === "<" ? c < 0 : op === ">" ? c > 0 : op === "<=" ? c <= 0 : c >= 0;
    }
    case "+":
      if (typeof a === "string" || typeof b === "string") return yaziya(a) + yaziya(b);
      if (Array.isArray(a) && Array.isArray(b)) return [...a, ...b];
      if (typeof a === "boolean" || typeof b === "boolean") {
        throw new TydHata("doğru/yanlış değerleriyle toplama yapılamaz.");
      }
      if (sayiMi(a) && sayiMi(b)) return buyukIslem(op, a, b);
      throw new TydHata(`${turAdi(a)} ile ${turAdi(b)} arasında toplama yapamam.`);
  }
  if (!sayiMi(a) || !sayiMi(b)) {
    const adlar = { "-": "çıkarma", "*": "çarpma", "/": "bölme", "%": "kalan" };
    throw new TydHata(`${turAdi(a)} ile ${turAdi(b)} arasında ${adlar[op]} yapamam.`);
  }
  if ((op === "/" || op === "%") && b == 0) throw new TydHata("Sıfıra bölünemez.");
  return buyukIslem(op, a, b);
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
  "sayı": sayiMi,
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
  const b = adet(bas, "parça");
  const s = adet(son, "parça");
  return [Math.max(b, 1) - 1, Math.max(Math.min(s, n), 0)];
}

/** sırala() için sıra (bütün hedeflerde aynı): sayılar sayı, yazılar alfabe, yanlış doğru'dan
 * önce, listeler öğe öğe; türleri ayrı olanlar yazılışlarıyla. */
function siraKarsilastir(p, q) {
  if (sayiMi(p) && sayiMi(q)) return karsilastir(p, q);
  if (typeof p === typeof q && ["number", "string", "boolean"].includes(typeof p)) return karsilastir(p, q);
  if (Array.isArray(p) && Array.isArray(q)) {
    for (let i = 0; i < Math.min(p.length, q.length); i++) {
      const c = siraKarsilastir(p[i], q[i]);
      if (c !== 0) return c;
    }
    return p.length - q.length;
  }
  return karsilastir(yaziya(p), yaziya(q));
}

/** Yazının harfleri (😀 tek harftir). Aynı yazıda harf harf ilerleyen döngüler (uzunluk + parça)
 * yavaşlamasın diye son yazı akılda tutulur. */
let sonYazi = "";
let sonHarfler = [];
function harfler(s) {
  if (s !== sonYazi) {
    sonYazi = s;
    sonHarfler = /[\ud800-\udfff]/.test(s) ? [...s] : null;    // null: yazının kendisi kullanılır
  }
  return sonHarfler;
}

/** sırala: sayılar ve yazılar karışıksa sıralanamaz (Python, Dart ve Godot'ta da aynı ileti). */
function siraDenetle(degerler) {
  const sayi = degerler.some(sayiMi);
  const yazi = degerler.some((d) => typeof d === "string");
  if (sayi && yazi) throw new TydHata("Liste sıralanamıyor: sayı ile yazı karşılaştırılamaz.");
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
    return yaziya(this.n);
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
  if (nesne instanceof Kayit) {
    nesne.a.set(ad, deger);
    return;
  }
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
  if (nesne instanceof Matematik || nesne instanceof Kayit || nesne instanceof Internet) return nesne.uye(ad);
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
          const k = anahtar(a[0]);
          if (nesne.has(k)) return nesne.get(k);
          if (a.length > 1) return a[1];
          throw new TydHata(`Sözlükte ${icYazi(a[0])} yok.`);
        });
      case "koy":
        return y(ad, 2, 2, (a) => { nesne.set(anahtarDenetle(a[0]), a[1]); return null; });
      case "içerir":
        return y(ad, 1, 1, (a) => nesne.has(anahtar(a[0])));
      case "çıkar":
        return y(ad, 1, 1, (a) => {
          const k = anahtar(a[0]);
          if (!nesne.has(k)) throw new TydHata(`Sözlükte ${icYazi(a[0])} yok; çıkarılamadı.`);
          nesne.delete(k);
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
          const ciftler = nesne.map((x, i) => [gore === undefined ? x : birle(gore, x), i, x]);
          siraDenetle(ciftler.map((c) => c[0]));
          siraAnahtarlari = new Map();
          ciftler.sort((p, q) => siraKarsilastir(p[0], q[0]) || p[1] - q[1]);
          siraAnahtarlari = null;
          ciftler.forEach((c, i) => { nesne[i] = c[2]; });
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
          const s = tamla(a[0]);
          if (!Number.isInteger(s) || s < 1 || s > nesne.length) {
            throw new TydHata(`Listede ${yaziya(s)}. öğe yok, listede ${nesne.length} öğe var.`);
          }
          return nesne[s - 1];
        });
      case "koy":
        return y(ad, 2, 2, (a) => {
          const s = tamla(a[0]);
          if (!Number.isInteger(s) || s < 1 || s > nesne.length) {
            throw new TydHata(`Listede ${yaziya(s)}. öğe yok, listede ${nesne.length} öğe var.`);
          }
          nesne[s - 1] = a[1];
          return null;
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
          : yaziya(a[0]) === "" ? [...nesne] : nesne.split(yaziya(a[0]))));
      case "içerir":
        return y(ad, 1, 1, (a) => nesne.includes(yaziya(a[0])));
      case "değiştir":
        return y(ad, 2, 2, (a) => nesne.replaceAll(yaziya(a[0]), () => yaziya(a[1])));
      case "kırp":
        return y(ad, 0, 0, () => nesne.trim());
      case "başlıyor_mu":
        return y(ad, 1, 1, (a) => nesne.startsWith(yaziya(a[0])));
      case "bitiyor_mu":
        return y(ad, 1, 1, (a) => nesne.endsWith(yaziya(a[0])));
      case "parça":
        return y(ad, 2, 2, (a) => {
          const h = harfler(nesne);
          const [i, j] = parcaAraligi((h ?? nesne).length, a[0], a[1]);
          return h ? h.slice(i, j).join("") : nesne.slice(i, j);
        });
      case "tekrar":
        return y(ad, 1, 1, (a) => nesne.repeat(Math.max(0, adet(a[0], "tekrar"))));
      case "harfler":
        return y(ad, 0, 0, () => [...nesne]);
      case "boş_mu":
        return y(ad, 0, 0, () => nesne.length === 0);
    }
    throw new TydHata(`yazı türünde "${ad}" diye bir şey yok.`);
  }
  throw new TydHata(`"${ad}" diye bir şey bulamadım.`);
}

/** Sayı girdisi; BigInt ondalığa çevrilir (karekök, sin ...). */
const sayi = (x, ad) => ondalik(sayiYaDaBuyuk(x, ad));

/** Sayı girdisi olduğu gibi: number ya da BigInt. */
function sayiYaDaBuyuk(x, ad) {
  if (sayiMi(x)) return x;
  throw new TydHata(`"${ad}" bir sayı bekliyor; burada ${turAdi(x)} var.`);
}

/** Okuldaki gibi yuvarlar: yarım yukarı gider (2.5 → 3, 2.675 → 2.68, -2.5 → -3). */
function yuvarla(x, basamak) {
  if (typeof x === "bigint") {
    if (basamak >= 0) return x;
    if (basamak < -30103) return 0;
    const k = 10n ** BigInt(-basamak);
    const m = ((x < 0n ? -x : x) * 2n + k) / (k * 2n) * k;
    return tamSayi(x < 0n ? -m : m);
  }
  if (!Number.isFinite(x) || (Number.isInteger(x) && basamak >= 0)) return x;
  const kat = 10 ** basamak;
  const buyukluk = Math.abs(x) * kat;
  if (buyukluk >= 2 ** 52) return x;             // yuvarlanacak basamağı kalmamış
  // Önce 15 basamağa: 2.675 * 100 = 267.49999999999994 aslında 267.5'tir.
  // 14 basamaktan uzunsa artığa yer yoktur: olduğu gibi yuvarlanır.
  const b = Math.floor((buyukluk >= 1e14 ? buyukluk : Number(buyukluk.toPrecision(15))) + 0.5) / kat;
  return b === 0 ? 0 : x < 0 ? -b : b;
}

function uc(a, daha) {
  const l = a.length === 1 && Array.isArray(a[0]) ? a[0] : a;
  if (l.length === 0) throw new TydHata("Boş listede en büyük/en küçük yok.");
  let en = l[0];
  for (const x of l.slice(1)) {
    if (!((sayiMi(x) && sayiMi(en)) || (typeof x === "string" && typeof en === "string"))) {
      throw new TydHata(`${turAdi(x)} ile ${turAdi(en)} karşılaştırılamaz.`);
    }
    if (daha(karsilastir(x, en))) en = x;
  }
  return en;
}

// ------------------------------------------------------------------ matematik
// kullan matematik. Açılar DERECE cinsindendir. Python (kitaplik/standart.py), Dart
// (yorumlayici.dart TydMatematik) ve oyun (tyd_oyun.gd) karşılıklarıyla aynıdır: tam değerler
// tam sayı olur; açı hesapları 12 basamağa yuvarlanır (sin(30) = 0.5, cos(90) = 0).
function mSade(x) {
  if (!Number.isFinite(x)) throw new TydHata("Sonuç çok büyük; hesaplanamıyor.");
  return x === 0 ? 0 : x;                         // -0 → 0
}

/** Tam sayının tam üssü tam çıkar: matematik.üs(2, 100). */
function mUs(x, u) {
  if (x == 0 && u < 0) throw new TydHata("Sıfıra bölünemez.");
  const t = tamDeger(x);
  const n = tamDeger(u);
  if (t !== null && n !== null && n >= 0n) {
    const r = Math.pow(Number(x), Number(u));
    if (Math.abs(r) < 2 ** 50) return Math.round(r);   // ondalık hesabın payı yarımdan az
    const b = t < 0n ? -t : t;
    if (b <= 1n) return b === 0n ? 0 : n % 2n === 0n ? 1 : Number(t);
    if (BigInt(bitSayisi(b) - 1) * n >= 100000n) throw new TydHata(BUYUDU);
    return tamSayi(t ** n);
  }
  const a = ondalik(x);
  const k = ondalik(u);
  if (a < 0 && k !== Math.floor(k)) throw new TydHata("Eksi bir sayının kesirli üssü alınamaz.");
  return mSade(Math.pow(a, k));
}

/** Aşağı / yukarı yuvarlar: 7.999999999999999 sekizdir; çok büyük a / b tam bölümden bulunur. */
function mYuvarla(x, yukari) {
  const t = tamla(x);
  if (typeof t === "bigint") return t;
  if (sonBolum && t === sonBolum[0]) {
    const [, a, b] = sonBolum;
    const ters = (a < 0n) !== (b < 0n);
    return tamSayi(a / b + (yukari ? (ters ? 0n : 1n) : ters ? -1n : 0n));
  }
  return mSade(yukari ? Math.ceil(t) : Math.floor(t));
}

function mYuv12(x) {
  const k = Math.floor(Math.abs(x) * 1e12 + 0.5) / 1e12;
  return x < 0 ? -k : k;
}

const mRadyan = (a) => a * Math.PI / 180;

export class Matematik {
  toString() { return "matematik kitaplığı"; }

  uye(ad) {
    const k = (n, f) => y(ad, n, n, (a) => f(a.map((e) => sayi(e, ad))));
    switch (ad) {
      case "pi":
        return Math.PI;
      case "karekök":
        return k(1, ([x]) => {
          if (x < 0) throw new TydHata("Eksi bir sayının karekökü alınamaz.");
          return mSade(Math.sqrt(x));
        });
      case "üs":
        return y(ad, 2, 2, (a) => mUs(sayiYaDaBuyuk(a[0], ad), sayiYaDaBuyuk(a[1], ad)));
      case "sin":
        return k(1, ([a]) => mSade(mYuv12(Math.sin(mRadyan(a)))));
      case "cos":
        return k(1, ([a]) => mSade(mYuv12(Math.cos(mRadyan(a)))));
      case "tan":
        return k(1, ([a]) => {
          const r = mRadyan(a);
          if (mYuv12(Math.cos(r)) === 0) throw new TydHata(`${yaziya(a)} derecenin tanjantı yok (tanımsız).`);
          return mSade(mYuv12(Math.tan(r)));
        });
      case "aşağı_yuvarla":
        return y(ad, 1, 1, (a) => mYuvarla(sayiYaDaBuyuk(a[0], ad), false));
      case "yukarı_yuvarla":
        return y(ad, 1, 1, (a) => mYuvarla(sayiYaDaBuyuk(a[0], ad), true));
      case "rastgele_ondalık":
        return k(0, () => Math.random());
      case "uzaklık":
        return k(4, ([x1, y1, x2, y2]) => {
          const dx = x2 - x1, dy = y2 - y1;
          return mSade(Math.sqrt(dx * dx + dy * dy));
        });
      case "açı":
        return k(4, ([x1, y1, x2, y2]) => {
          if (x1 === x2 && y1 === y2) throw new TydHata("İki nokta aynı yerde; aradaki açı bulunamaz.");
          return mSade(mYuv12(Math.atan2(y2 - y1, x2 - x1) * 180 / Math.PI));
        });
    }
    throw new TydHata(`matematik kitaplığında "${ad}" diye bir şey yok.`);
  }
}

// ------------------------------------------------------------------ kayıt ve internet
// kullan internet: al, veri_al, indir, gönder (Node.js 18+ ve tarayıcıda fetch). Anlamı ve
// iletileri Python (kitaplik/standart.py _Internet) ve Dart (yorumlayici.dart TydInternet)
// karşılıklarıyla aynıdır. Komutlar Promise döndürür; üretilen kod bunları bekler (await).
// İnternetten gelen JSON nesnesi kayıttır (hava.sıcaklık); {"(sözlük)": ...} işaretli olan sözlük.

/** JSON nesnesi: alanlarına noktayla ulaşılır (kişi.ad). Alanlar sıralı bir Map'te. */
export class Kayit {
  constructor(alanlar) {
    this.a = new Map(alanlar);
  }

  uye(ad) {
    if (ad === "öğe") {
      return y(ad, 1, 1, (g) => {
        const k = g[0];
        if (typeof k === "number" && Number.isInteger(k)) {
          const degerler = [...this.a.values()];
          if (k < 1 || k > degerler.length) {
            throw new TydHata(`Kayıtta ${k}. değer yok, ${degerler.length} değer var.`);
          }
          return degerler[k - 1];
        }
        return this.alan(yaziya(k));
      });
    }
    if (ad === "anahtarlar") return y(ad, 0, 0, () => [...this.a.keys()]);
    return this.alan(ad);
  }

  alan(ad) {
    if (this.a.has(ad)) return this.a.get(ad);
    throw new TydHata(`Bu kayıtta "${ad}" yok; olanlar: ${this.a.size ? [...this.a.keys()].join(", ") : "(boş)"}.`);
  }

  toString() {
    return "kayıt(" + [...this.a].map(([k, v]) => `${k}: ${icYazi(v)}`).join(", ") + ")";
  }

  toJSON() {
    return Object.fromEntries(this.a);
  }
}

const SOZLUK_ISARETI = "(sözlük)";
const isaretAnahtari = (k) => typeof k === "string" || sayiMi(k);

/** JSON yazısını okur; number'a sığmayan tam sayılar yuvarlanmaz (BigInt olur). */
export function jsonOku(metin) {
  if (!/\d{16}/.test(metin)) return JSON.parse(metin);
  const isaretli = metin.replace(/"[^"\\]*(?:\\[^][^"\\]*)*"|-?\d+(?:\.\d+)?(?:[eE][-+]?\d+)?/g,
    (p) => (p.length > 15 && /^-?\d+$/.test(p) ? `"\\u0001tyd:${p}"` : p));
  return JSON.parse(isaretli, (_k, v) => (typeof v === "string" && v.startsWith("\u0001tyd:")
    ? tamSayi(BigInt(v.slice(5))) : v));
}

/** JSON → TYD değeri: diziler liste, işaretli nesneler sözlük, öteki nesneler kayıt olur. */
export function tydDen(x) {
  if (Array.isArray(x)) return x.map(tydDen);
  if (x !== null && typeof x === "object") {
    const anahtarlar = Object.keys(x);
    if (anahtarlar.length === 1 && anahtarlar[0] === SOZLUK_ISARETI) {
      const ic = x[SOZLUK_ISARETI];
      if (Array.isArray(ic) && ic.every((c) => Array.isArray(c) && c.length === 2 && isaretAnahtari(c[0]))) {
        return new Map(ic.map(([k, v]) => [anahtar(k), tydDen(v)]));
      }
      if (ic !== null && typeof ic === "object" && !Array.isArray(ic)) {
        return new Map(Object.entries(ic).map(([k, v]) => [k, tydDen(v)]));
      }
    }
    return new Kayit(Object.entries(x).map(([k, v]) => [k, tydDen(v)]));
  }
  return x;
}

/** TYD değeri → JSON (nesneler sıralı Map). isaretli değilse (internet) sözlük düz nesne olur. */
export function jsonE(x, isaretli = true) {
  if (x instanceof Kayit) return new Map([...x.a].map(([k, v]) => [k, jsonE(v, isaretli)]));
  if (x instanceof Map) {
    if (!isaretli) {
      return new Map([...x].map(([k, v]) => [typeof k === "string" ? k : yaziya(k), jsonE(v, false)]));
    }
    if ([...x.keys()].every((k) => typeof k === "string")) {
      return new Map([[SOZLUK_ISARETI, new Map([...x].map(([k, v]) => [k, jsonE(v)]))]]);
    }
    return new Map([[SOZLUK_ISARETI, [...x].map(([k, v]) => [k, jsonE(v)])]]);
  }
  if (x instanceof TydKayit) return new Map(x.tur.alanlar.map(([a]) => [a, jsonE(x.d.get(a), isaretli)]));
  if (Array.isArray(x)) return x.map((e) => jsonE(e, isaretli));
  if (x === null || x === undefined) return null;
  if (typeof x === "string" || sayiMi(x) || typeof x === "boolean") return x;
  return yaziya(x);
}

/** JSON yazısı Python'un json.dumps'ı gibi (", " ve ": " ayraçlarıyla): her hedef aynı yazıyı gönderir. */
export function jsonMetni(x) {
  if (x instanceof Map) return "{" + [...x].map(([k, v]) => `${JSON.stringify(k)}: ${jsonMetni(v)}`).join(", ") + "}";
  if (Array.isArray(x)) return "[" + x.map(jsonMetni).join(", ") + "]";
  return typeof x === "bigint" ? String(x) : JSON.stringify(x);
}

const NEDENLER = {
  401: "giriş gerekiyor", 403: "bu sayfaya izin yok", 404: "sayfa bulunamadı",
  429: "çok sık istek yapıldı, biraz bekle", 500: "sitede bir sorun var", 503: "site şu an meşgul",
};

const tarayicida = () => typeof window !== "undefined" && typeof document !== "undefined";

/** İstek (veri verilirse POST, JSON). Döndürür: { durum, govde (Uint8Array), tur (Content-Type) }. */
async function internetIstek(adres, veri, sure = 20) {
  const a = yaziya(adres).trim();
  const k = a.toLowerCase();
  if (!k.startsWith("http://") && !k.startsWith("https://")) {
    throw new TydHata(`"${a}" bir internet adresine benzemiyor; https:// ile başlamalı.`);
  }
  if (typeof fetch !== "function") {
    throw new TydHata("internet için Node.js 18 ya da daha yeni bir sürüm gerekiyor.");
  }
  const secenek = { headers: {}, signal: AbortSignal.timeout(sure * 1000) };
  if (!tarayicida()) secenek.headers["User-Agent"] = "TurKod-TYD/1.0";
  if (veri !== undefined) {
    secenek.method = "POST";
    secenek.headers["Content-Type"] = "application/json; charset=utf-8";
    secenek.body = veri;
  }
  let sonuc;
  try {
    const yanit = await fetch(a, secenek);
    sonuc = { durum: yanit.status, tur: yanit.headers.get("content-type"),
      govde: new Uint8Array(await yanit.arrayBuffer()) };
  } catch (h) {
    throw new TydHata(internetSorunu(a, h));
  }
  if (sonuc.durum >= 400) {
    throw new TydHata(`${a} açılamadı: ${NEDENLER[sonuc.durum] ?? "site hata verdi"} (${sonuc.durum}).`);
  }
  return sonuc;
}

function internetSorunu(a, h) {
  const zaman = `${a} çok geç cevap verdi; internetini kontrol edip yeniden dene.`;
  const baglanti = `${a} adresine bağlanamadım. İnternete bağlı mısın? Adres doğru mu?`;
  if (h && (h.name === "TimeoutError" || h.name === "AbortError")) return zaman;
  if (tarayicida()) {
    // fetch yalnızca "olmadı" der. Tarayıcı çevrimdışıysa bağlantı yoktur; değilse çoğunlukla
    // site tarayıcıdan okunmaya izin vermiyordur (CORS) ya da adres yanlıştır.
    if (typeof navigator !== "undefined" && navigator.onLine === false) return baglanti;
    return `${a} okunamadı: Bu site tarayıcıdan okunmaya izin vermiyor (ya da adres yanlış). ` +
      "Aynı program bilgisayarda çalışınca okuyabilir.";
  }
  const kod = h && h.cause ? h.cause.code || h.cause.name : "";
  if (["UND_ERR_CONNECT_TIMEOUT", "UND_ERR_HEADERS_TIMEOUT", "UND_ERR_BODY_TIMEOUT", "ETIMEDOUT",
    "ConnectTimeoutError", "HeadersTimeoutError", "BodyTimeoutError"].includes(kod)) return zaman;
  return baglanti;
}

/** Gövde yazıya: Content-Type'taki karakter kümesiyle (yoksa UTF-8); bozuk baytlar � olur. */
function internetYazisi(y) {
  const m = /charset\s*=\s*"?([^";\s]+)/i.exec(y.tur || "");
  const k = (m ? m[1] : "utf-8").toLowerCase();
  if (["iso-8859-1", "latin1", "latin-1", "l1"].includes(k)) {
    let s = "";
    for (const b of y.govde) s += String.fromCharCode(b);
    return s;
  }
  return new TextDecoder("utf-8", { ignoreBOM: true }).decode(y.govde);
}

export class Internet {
  toString() { return "internet kitaplığı"; }

  uye(ad) {
    switch (ad) {
      case "al":
        return y(ad, 1, 1, async (a) => internetYazisi(await internetIstek(a[0])));
      case "veri_al":
        return y(ad, 1, 1, async (a) => {
          const metin = internetYazisi(await internetIstek(a[0]));
          let veri;
          try {
            veri = jsonOku(metin);
          } catch {
            throw new TydHata(`${yaziya(a[0])} veri (JSON) vermedi; yazı için internet.al kullan.`);
          }
          return tydDen(veri);
        });
      case "indir":
        return y(ad, 2, 2, async (a) => {
          if (tarayicida()) {
            throw new TydHata("Web sayfası bilgisayara dosya kaydedemez; internet.indir yerine " +
              "internet.al ya da internet.veri_al kullan.");
          }
          const yanit = await internetIstek(a[0], undefined, 60);
          const dosya = yaziya(a[1]);
          const fs = await import("node:fs/promises");
          try {
            await fs.writeFile(dosya, yanit.govde);
          } catch {
            throw new TydHata(`"${dosya}" dosyasına yazılamadı. Klasörü var mı, adı doğru mu?`);
          }
          return null;
        });
      case "gönder":
        return y(ad, 2, 2, async (a) =>
          internetYazisi(await internetIstek(a[0], jsonMetni(jsonE(a[1], false)))));
    }
    throw new TydHata(`internet kitaplığında "${ad}" diye bir şey yok.`);
  }
}

/** kullan <alan>: JavaScript'te matematik (saf hesap) ve internet (fetch) var. */
export function alanAc(ad) {
  if (ad === "matematik") return new Matematik();
  if (ad === "internet") return new Internet();
  throw new TydHata(`"${ad}" hazır kitaplığı burada çalışmıyor.`);
}

/** İki uç da dahil rastgele tam sayı; rastgele(6, 1) de olur. */
function rastgeleTam(p, q) {
  if (typeof p === "number" && typeof q === "number" && Math.abs(q - p) < SINIR - 1) {
    return Math.min(p, q) + Math.floor(Math.random() * (Math.abs(q - p) + 1));
  }
  const a = BigInt(p);
  const b = BigInt(q);
  const n = (a < b ? b - a : a - b) + 1n;
  let r = 0n;
  for (let i = -8; i < n.toString(16).length; i += 8) r = (r << 32n) + BigInt(Math.floor(Math.random() * 2 ** 32));
  return tamSayi((a < b ? a : b) + (r % n));
}

export const yerlesikler = {
  "uzunluk": y("uzunluk", 1, 1, (a) => {
    const x = a[0];
    if (Array.isArray(x)) return x.length;
    if (x instanceof Map) return x.size;
    if (typeof x === "string") return (harfler(x) ?? x).length;
    throw new TydHata(`${turAdi(x)} türünün uzunluğu olmaz.`);
  }),
  "liste": y("liste", 0, null, (a) => [...a]),
  "sayıya": y("sayıya", 1, 1, (a) => {
    const x = a[0];
    if (sayiMi(x)) return x;
    const m = yaziya(x).trim().replace(",", ".");
    const n = Number(m);
    // "0x10", "NaN" sayı değildir: bütün hedeflerde aynı biçim geçerlidir
    if (!/^[+-]?([0-9]+\.?[0-9]*|\.[0-9]+)([eE][+-]?[0-9]+)?$/.test(m)) throw new TydHata(`"${yaziya(x)}" bir sayıya çevrilemiyor.`);
    if (/^[+-]?[0-9]+$/.test(m) && !Number.isSafeInteger(n)) {
      if (m.replace(/^[+-]?0*/, "").length > 30103) throw new TydHata(BUYUDU);
      return tamSayi(BigInt(m.replace("+", "")));
    }
    return n;
  }),
  "yazıya": y("yazıya", 1, 1, (a) => yaziya(a[0])),
  "girdi": y("girdi", 0, 1, () => {
    throw new TydHata("Kitaplıkta girdi kullanılamaz; bilgiyi komutun girdisi olarak verin.");
  }),
  "rastgele": y("rastgele", 2, 2, (a) => {
    const p = tamla(sayiYaDaBuyuk(a[0], "rastgele"));
    const q = tamla(sayiYaDaBuyuk(a[1], "rastgele"));
    return rastgeleTam(typeof p === "number" ? Math.trunc(p) : p, typeof q === "number" ? Math.trunc(q) : q);
  }),
  "aralık": y("aralık", 1, 2, (a) => {
    let p = 1;
    let q = tamla(sayiYaDaBuyuk(a[0], "aralık"));
    if (a.length === 2) {
      p = q;
      q = tamla(sayiYaDaBuyuk(a[1], "aralık"));
    }
    let adim = a.adli && a.adli["adım"] !== undefined ? tamla(sayiYaDaBuyuk(a.adli["adım"], "aralık")) : 1;
    if (adim === 0) throw new TydHata("aralık'ın adımı 0 olamaz.");
    const l = [];
    if ([p, q, adim].some((x) => typeof x === "bigint")) {
      if ([p, q, adim].every((x) => tamDeger(x) !== null)) {
        const [bas, son, ad] = [p, q, adim].map(BigInt);
        for (let i = bas; ad > 0n ? i <= son : i >= son; i += ad) l.push(tamSayi(i));
        return l;
      }
      [p, q, adim] = [p, q, adim].map(ondalik);
    }
    if (![p, q, adim].every(Number.isInteger)) {
      // aralık(0, 1, adım: 0.25): 0, 0.25, 0.5, 0.75, 1 (küçük yuvarlama artıkları temizlenir)
      const n = (q - p) / adim;
      for (let i = 0; n >= 0 && i <= Math.floor(n + 1e-9); i++) l.push(Number((p + i * adim).toFixed(10)));
      return l;
    }
    if (adim > 0) for (let i = p; i <= q; i += adim) l.push(i);
    else for (let i = p; i >= q; i += adim) l.push(i);
    return l;
  }),
  "yuvarla": y("yuvarla", 1, 2, (a) => {
    const x = sayiYaDaBuyuk(a[0], "yuvarla");
    const b = a.length > 1 ? adet(a[1], "yuvarla") : 0;
    return yuvarla(x, b);
  }),
  "mutlak": y("mutlak", 1, 1, (a) => {
    const x = sayiYaDaBuyuk(a[0], "mutlak");
    return x < 0 ? -x : typeof x === "number" ? Math.abs(x) : x;
  }),
  "en_büyük": y("en_büyük", 1, null, (a) => uc(a, (c) => c > 0)),
  "en_küçük": y("en_küçük", 1, null, (a) => uc(a, (c) => c < 0)),
  "toplam": y("toplam", 1, 1, (a) => {
    const l = a[0];
    if (!Array.isArray(l)) throw new TydHata("toplam bir liste bekliyor.");
    return l.reduce((t, x) => islem("+", t, sayiYaDaBuyuk(x, "toplam")), 0);
  }),
  "hata_ver": y("hata_ver", 1, 1, (a) => {
    throw new TydHata(yaziya(a[0]));
  }),
};
