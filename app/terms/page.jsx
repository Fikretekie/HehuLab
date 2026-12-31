import LegalPage from "../../components/LegalPage";

export const metadata = { title: "Terms of Service: HehuLab" };

const CONTACT = "hehulabai@gmail.com";

export default function Terms() {
  return (
    <LegalPage title="Terms of Service" updated="December 8, 2026">
      <p>
        These terms are the agreement between you and <b>Mesob International</b> (Ohio, USA), which runs HehuLab (hehulab.org):
        HehuLab Education and HehuLab Studio. By making an account or using HehuLab, you agree to them.
      </p>

      <h2>Your account</h2>
      <ul>
        <li>Give a real email and keep your password safe. You are responsible for what happens in your account.</li>
        <li>Education accounts for children are made and managed by a parent or guardian.</li>
        <li>You must be <b>18 or older</b> to use HehuLab Studio, including its AI script writer. Children use HehuLab
          Education only, through a parent's or guardian's account.</li>
        <li>The Studio is in <b>beta</b>: some features may change, and we may limit who can make videos while we test.</li>
      </ul>

      <h2>Making videos in the Studio</h2>
      <ul>
        <li><b>You own what you make.</b> The words, pictures and logo you bring stay yours, and you may use your finished videos,
          including on YouTube and for your business.</li>
        <li>Only upload pictures, logos and words that are <b>yours or that you have the right to use</b>.</li>
        <li>Do not use HehuLab to make content that is illegal, hateful, violent, sexual, harassing, or that deceives people — for
          example fake news, or making it look like a real person said or did something they did not.</li>
        <li>Our AI presenters, AI teachers and AI voices are made by AI. Do not present them as real people.</li>
        <li>Every video carries a small “Made with AI” mark. Do not remove it.</li>
        <li>We may refuse or remove content that breaks these rules, and close accounts that keep breaking them.</li>
      </ul>

      <h2>Prices and payment</h2>
      <ul>
        <li>You see the price before anything is made, and you pay before the video is made. Prices are in US dollars.</li>
        <li>In the easy way of making a film you pay before we draw all its pictures; 10 picture changes are in the price. You can stop before we start making the film: you then pay only the pictures
          that are drawn already, and the rest stays on your account as credit for another film.</li>
        <li>The 3 free pictures are given once for each person. There is a daily limit for all visitors together.</li>
        <li>If we cannot make your video, you are <b>not charged</b> for it, or we refund you.</li>
        <li>Promo codes and discounts work only as described and only until their end date.</li>
      </ul>

      <h2>AI is not perfect</h2>
      <p>AI voices, pictures and lip sync can make mistakes — a word said wrongly, a strange picture. Please watch your video before
        you publish it. If something is clearly our mistake, tell us and we will fix or remake it.</p>

      <h2>Education</h2>
      <p>Lessons, games and reports help children learn, but they are not a replacement for school or a teacher's judgement.</p>

      <h2>Our responsibility</h2>
      <p>We work hard to keep HehuLab running and your files safe, but we provide it “as is”. As far as the law allows, our
        responsibility for any problem is limited to the amount you paid us in the last 3 months.</p>

      <h2>Changes and law</h2>
      <p>We may update these terms; for big changes we tell you by email first. These terms follow the laws of the State of Ohio, USA.</p>

      <h2>Contact</h2>
      <p>Mesob International · Ohio, USA · <a className="font-bold text-brand" href={`mailto:${CONTACT}`}>{CONTACT}</a></p>
    </LegalPage>
  );
}
