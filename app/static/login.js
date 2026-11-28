(function () {
  const $ = id => document.getElementById(id);
  const form = $("f"), user = $("u"), pass = $("p"), button = $("go"), buttonText = $("gol");
  const err = $("err"), errText = $("errt"), caps = $("caps");

  const TXT = {
    tr: {
      pageTitle: "MIRAS | Güvenli Giriş",
      heroTitle: "Web uygulamalarınızı <span>gerçek zamanlı</span> koruyun.",
      heroLead: "WAF trafiğini, tehdit sinyallerini ve engelleme politikalarını tek bir operasyon merkezinden izleyin ve yönetin.",
      f1t: "Canlı telemetri", f1s: "İstekler anlık analiz edilir, saldırı sinyalleri etiketlenir.",
      f2t: "Esnek politika yönetimi", f2s: "İzleme ve engelleme modları arasında kontrollü geçiş.",
      f3t: "Derinlemesine inceleme", f3s: "Olayları IP, zaman ve saldırı türüne göre filtreleyin.",
      copy: "© 2026 MIRAS · Tüm hakları saklıdır.",
      title: "Oturum açın",
      sub: "Devam etmek için yetkili hesap bilgilerinizi girin.",
      userLbl: "KULLANICI ADI", userPh: "kullanici.adi",
      passLbl: "ŞİFRE",
      submit: "Giriş yap",
      verifying: "Doğrulanıyor…",
      redirecting: "Yönlendiriliyor…",
      note: "Bu sistem yalnızca yetkili personel içindir. Tüm erişim girişimleri kayıt altına alınır.",
      caps: "Caps Lock açık.",
      reqErr: "Kullanıcı adı ve şifre gereklidir.",
      failErr: "Giriş başarısız.",
      netErr: "Sunucuya ulaşılamadı. Bağlantınızı kontrol edin.",
    },
    en: {
      pageTitle: "MIRAS | Secure Sign In",
      heroTitle: "Protect your web applications in <span>real time</span>.",
      heroLead: "Monitor and manage WAF traffic, threat signals, and blocking policies from a single operations center.",
      f1t: "Live telemetry", f1s: "Requests are analyzed instantly and attack signals are tagged.",
      f2t: "Flexible policy control", f2s: "Controlled transition between monitor and block modes.",
      f3t: "Deep inspection", f3s: "Filter events by IP, time range, and attack category.",
      copy: "© 2026 MIRAS · All rights reserved.",
      title: "Sign in",
      sub: "Enter your authorized credentials to continue.",
      userLbl: "USERNAME", userPh: "username",
      passLbl: "PASSWORD",
      submit: "Sign in",
      verifying: "Verifying…",
      redirecting: "Redirecting…",
      note: "This system is restricted to authorized personnel. All access attempts are logged.",
      caps: "Caps Lock is on.",
      reqErr: "Username and password are required.",
      failErr: "Authentication failed.",
      netErr: "Could not reach server. Please check your connection.",
    },
  };

  let lang = localStorage.getItem("waf_lang") === "en" ? "en" : "tr";
  function applyLang(l) {
    lang = l === "en" ? "en" : "tr";
    localStorage.setItem("waf_lang", lang);
    document.documentElement.lang = lang;
    const t = TXT[lang];
    document.title = t.pageTitle;
    $("lHeroTitle").innerHTML = t.heroTitle;
    $("lHeroLead").textContent = t.heroLead;
    $("lF1T").textContent = t.f1t; $("lF1S").textContent = t.f1s;
    $("lF2T").textContent = t.f2t; $("lF2S").textContent = t.f2s;
    $("lF3T").textContent = t.f3t; $("lF3S").textContent = t.f3s;
    $("lCopy").textContent = t.copy;
    $("lTitle").textContent = t.title;
    $("lSub").textContent = t.sub;
    $("lUserLbl").textContent = t.userLbl;
    user.placeholder = t.userPh;
    $("lPassLbl").textContent = t.passLbl;
    if (!button.disabled) buttonText.textContent = t.submit;
    $("lNote").textContent = t.note;
    document.querySelectorAll(".l-lang").forEach(b => b.classList.toggle("active", b.dataset.lang === lang));
  }
  document.querySelectorAll(".l-lang").forEach(b => b.addEventListener("click", () => applyLang(b.dataset.lang)));
  applyLang(lang);

  $("eye").onclick = () => { pass.type = pass.type === "password" ? "text" : "password"; pass.focus(); };
  pass.addEventListener("keyup", e => { caps.textContent = e.getModifierState?.("CapsLock") ? TXT[lang].caps : ""; });
  pass.addEventListener("blur", () => { caps.textContent = ""; });

  function fail(message) {
    errText.textContent = message;
    err.classList.add("show");
    form.classList.remove("shake");
    void form.offsetWidth;
    form.classList.add("shake");
  }

  function setLoading(on, text) {
    button.disabled = on;
    form.classList.toggle("loading", on);
    buttonText.textContent = text;
  }

  form.addEventListener("submit", async e => {
    e.preventDefault();
    err.classList.remove("show");
    const t = TXT[lang];
    if (!user.value.trim() || !pass.value) return fail(t.reqErr);
    setLoading(true, t.verifying);
    try {
      const r = await fetch("/__waf__/login", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ username: user.value.trim(), password: pass.value }),
      });
      if (r.ok) { buttonText.textContent = t.redirecting; location.href = "/__waf__/"; return; }
      let j = {};
      try { j = await r.json(); } catch (_) {}
      fail(j.detail || t.failErr);
      pass.value = "";
      pass.focus();
    } catch (_) {
      fail(t.netErr);
    }
    setLoading(false, t.submit);
  });
})();
