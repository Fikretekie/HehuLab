import LegalPage from "../../components/LegalPage";

export const metadata = { title: "Privacy Policy: HehuLab" };

const CONTACT = "hehulabai@gmail.com";

export default function Privacy() {
  return (
    <LegalPage title="Privacy Policy" updated="December 25, 2026">
      <p>
        HehuLab (hehulab.org) is run by <b>Mesob International</b>, Ohio, USA. It has two parts: <b>HehuLab Education</b>
        (language and math learning for children and adults) and <b>HehuLab Studio</b> (making videos and voices with AI).
        This page explains, in plain words, what we collect, why, and what you can ask us to do with it.
      </p>

      <h2>What we collect</h2>
      <ul>
        <li><b>Your account:</b> your name, email address, the country you choose, and whether you came for Studio, Education or both.
          If you sign in with Google, Google shares only your name and email with us — never your password.</li>
        <li><b>What you make in the Studio:</b> the words you type, the pictures and logo you upload, your saved look (channel name,
          intro, outro, voice, presenter) and the videos and voices we make for you.</li>
        <li><b>Orders and payments:</b> what you ordered, the price and whether it was paid. Card details are handled by our
          payment providers (Stripe and PayPal). We never see or store your card number.</li>
        <li><b>Learning progress (Education):</b> the language, level, lessons done and prizes, so the next lesson fits.</li>
        <li><b>Basic technical data:</b> the server logs that every website keeps (time, page, errors), to keep HehuLab working and safe.
          For the free pictures we also keep a scrambled code of your computer and internet address, so that one person gets them once.</li>
      </ul>

      <h2>Why we use it</h2>
      <ul>
        <li>To run your account, make what you order, and let you download it again later.</li>
        <li>To send you the emails you need (your sign-in code, order and payment notices) from no-reply@hehulab.org.</li>
        <li>To understand how many people use HehuLab and fix problems.</li>
      </ul>
      <p>We do <b>not</b> sell your data, and we do not show advertising.</p>

      <h2>Maps</h2>
      <p>Map data: borders and water from Natural Earth; positions of places from GeoNames (CC BY 4.0), © OpenStreetMap contributors and Wikipedia; land heights from Terrain Tiles
        (Mapzen / Tilezen: SRTM, GMTED2010, ETOPO1 and other public data).</p>

      <h2>AI and your content</h2>
      <ul>
        <li>Our AI voices and moving AI video run on <b>our own servers</b> (Amazon Web Services).</li>
        <li>To plan, write, draw and check a Studio video, your script and the pictures for it (also sample pictures you add) are sent to
          <b>other AI companies</b> that do this work for us: OpenAI (USA), Alibaba&apos;s Qwen and ByteDance&apos;s Seedream (China, through
          OpenRouter, USA) and Anthropic&apos;s Claude (USA). Please don&apos;t put private information about people in a script.</li>
        <li>We do <b>not</b> use what you upload to train our AI unless you clearly agree to it first.</li>
        <li>Our AI teachers and AI presenters are made by AI — they are not real people. Every Studio video is marked “Made with AI”.</li>
      </ul>

      <h2>Children</h2>
      <p>
        HehuLab Education is made for children, but accounts are created and managed by <b>parents or guardians</b>. We collect only
        what a lesson needs (the child's first name if you give it, the level and progress). We do not use children's voices to train
        our AI and we do not show children advertising. A parent can ask us at any time to see or delete their child's information.
      </p>

      <h2>Where it is kept and who helps us</h2>
      <ul>
        <li><b>Amazon Web Services</b> (USA) — hosting, storage, sign-in (Amazon Cognito) and email (Amazon SES).</li>
        <li><b>Google</b> — only if you choose “Continue with Google”.</li>
        <li><b>Stripe</b> and <b>PayPal</b> — only when you pay.</li>
      </ul>
      <p>Your browser also keeps small items for you (your login and your settings). We use no advertising cookies.</p>

      <h2>How long we keep it</h2>
      <p>We keep your account and your videos while your account is open. If you delete your account, we delete your data within
        30 days, except what the law requires us to keep (for example payment records).</p>

      <h2>Your choices</h2>
      <ul>
        <li>See, correct or download your information, or delete your account: email <a className="font-bold text-brand" href={`mailto:${CONTACT}`}>{CONTACT}</a>.</li>
        <li>Stop non-essential emails at any time.</li>
      </ul>

      <h2>Changes</h2>
      <p>If we change this policy, we update the date at the top, and for big changes we email you first.</p>

      <h2>Contact</h2>
      <p>Mesob International · Ohio, USA · <a className="font-bold text-brand" href={`mailto:${CONTACT}`}>{CONTACT}</a></p>
    </LegalPage>
  );
}
