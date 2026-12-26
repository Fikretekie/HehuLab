// 🔐 HehuLab accounts — talks straight to AWS Cognito (no extra library).
// The login settings come from /studio-config.json ("auth"), written by studio-server/deploy/studio_auth.sh.
// Passwords go only to Amazon Cognito; this browser keeps the login tokens (not the password).
import { studioConfig } from "./studioApi";

const STORE = "hehu.session";

async function cognito(action, body) {
  const { auth } = await studioConfig();
  if (!auth) throw new Error("Accounts are not switched on yet.");
  const r = await fetch(`https://cognito-idp.${auth.region}.amazonaws.com/`, {
    method: "POST",
    headers: { "content-type": "application/x-amz-json-1.1", "x-amz-target": `AWSCognitoIdentityProviderService.${action}` },
    body: JSON.stringify({ ClientId: auth.clientId, ...body }),
  });
  const data = await r.json().catch(() => ({}));
  if (!r.ok) throw new Error(plain(data.__type || "", data.message || ""));
  return data;
}

// Amazon's error names -> words people understand
function plain(type, msg) {
  if (type.includes("UserNotConfirmed")) return "NOT_CONFIRMED";
  if (type.includes("NotAuthorized")) return "That email or password is not right.";
  if (type.includes("UsernameExists")) return "There is already an account with this email. Please log in.";
  if (type.includes("CodeMismatch")) return "That code is not right. Please check the email again.";
  if (type.includes("ExpiredCode")) return "That code is too old. Press “Send a new code”.";
  if (type.includes("InvalidPassword")) return "The password needs at least 8 letters and at least one number.";
  if (type.includes("LimitExceeded") || type.includes("TooManyRequests")) return "Too many tries. Please wait a few minutes.";
  if (type.includes("InvalidParameter")) return msg || "Please check what you typed.";
  return msg || "Something went wrong. Please try again.";
}

function decode(jwt) {
  try {
    const b = jwt.split(".")[1].replace(/-/g, "+").replace(/_/g, "/");
    return JSON.parse(decodeURIComponent(escape(atob(b))));
  } catch {
    return {};
  }
}

function save(s) {
  try {
    if (s) localStorage.setItem(STORE, JSON.stringify(s));
    else localStorage.removeItem(STORE);
  } catch {}
  window.dispatchEvent(new Event("hehu-session"));
}

export async function authReady() {
  return Boolean((await studioConfig()).auth);
}

export function currentUser() {
  try {
    const s = JSON.parse(localStorage.getItem(STORE) || "null");
    if (!s) return null;
    const c = decode(s.idToken);
    return { email: c.email, name: c.name || (c.email || "").split("@")[0], expires: s.expires, refreshToken: s.refreshToken };
  } catch {
    return null;
  }
}

export const signUp = (email, password, name) =>
  cognito("SignUp", {
    Username: email.trim().toLowerCase(),
    Password: password,
    UserAttributes: [{ Name: "email", Value: email.trim().toLowerCase() }, ...(name ? [{ Name: "name", Value: name.trim() }] : [])],
  });

export const confirmSignUp = (email, code) => cognito("ConfirmSignUp", { Username: email.trim().toLowerCase(), ConfirmationCode: code.trim() });
export const resendCode = (email) => cognito("ResendConfirmationCode", { Username: email.trim().toLowerCase() });
export const forgotPassword = (email) => cognito("ForgotPassword", { Username: email.trim().toLowerCase() });
export const resetPassword = (email, code, password) =>
  cognito("ConfirmForgotPassword", { Username: email.trim().toLowerCase(), ConfirmationCode: code.trim(), Password: password });

export async function signIn(email, password) {
  const r = await cognito("InitiateAuth", {
    AuthFlow: "USER_PASSWORD_AUTH",
    AuthParameters: { USERNAME: email.trim().toLowerCase(), PASSWORD: password },
  });
  const t = r.AuthenticationResult;
  save({ idToken: t.IdToken, accessToken: t.AccessToken, refreshToken: t.RefreshToken, expires: Date.now() + t.ExpiresIn * 1000 });
  return currentUser();
}

// A fresh login token for the Studio server (renewed with the refresh token when it is old). null = not logged in.
export async function getIdToken() {
  let s;
  try {
    s = JSON.parse(localStorage.getItem(STORE) || "null");
  } catch {
    return null;
  }
  if (!s) return null;
  if (s.expires - Date.now() > 2 * 60 * 1000) return s.idToken;
  try {
    const r = await cognito("InitiateAuth", { AuthFlow: "REFRESH_TOKEN_AUTH", AuthParameters: { REFRESH_TOKEN: s.refreshToken } });
    const t = r.AuthenticationResult;
    save({ ...s, idToken: t.IdToken, accessToken: t.AccessToken, expires: Date.now() + t.ExpiresIn * 1000 });
    return t.IdToken;
  } catch {
    save(null); // the login is too old: log in again
    return null;
  }
}

export function signOut() {
  save(null);
  try { ["hehu.studioBrand", "hehu-usual"].forEach((k) => localStorage.removeItem(k)); } catch {} // 🏷️ Dec 26: my logo + settings are on my account, not for the next person here
}

// ---------- Google / Facebook / Apple (Cognito's login pages, with PKCE) ----------
// studio_social.sh switches each one on and lists it in /studio-config.json  auth.providers  (e.g. ["Google"]).
const COGNITO_NAME = { Google: "Google", Facebook: "Facebook", Apple: "SignInWithApple" };
const PKCE = "hehu.pkce";

function b64url(bytes) {
  return btoa(String.fromCharCode(...new Uint8Array(bytes))).replace(/\+/g, "-").replace(/\//g, "_").replace(/=+$/, "");
}
const back = () => `${window.location.origin}/studio/login/`;

export async function socialReady(provider) {
  const { auth } = await studioConfig();
  return Boolean(auth && (auth.providers || []).includes(COGNITO_NAME[provider]));
}

export async function socialStart(provider) {
  const { auth } = await studioConfig();
  const verifier = b64url(crypto.getRandomValues(new Uint8Array(48)));
  const state = b64url(crypto.getRandomValues(new Uint8Array(16)));
  const challenge = b64url(await crypto.subtle.digest("SHA-256", new TextEncoder().encode(verifier)));
  try {
    sessionStorage.setItem(PKCE, JSON.stringify({ verifier, state }));
  } catch {}
  const q = new URLSearchParams({
    identity_provider: COGNITO_NAME[provider], response_type: "code", client_id: auth.clientId, redirect_uri: back(),
    scope: "openid email profile", state, code_challenge: challenge, code_challenge_method: "S256",
  });
  window.location.href = `https://${auth.domain}/oauth2/authorize?${q}`;
}

// Back from Google: swap the one-time code for the login tokens.
export async function socialFinish(code, state) {
  const { auth } = await studioConfig();
  let saved = {};
  try {
    saved = JSON.parse(sessionStorage.getItem(PKCE) || "{}");
    sessionStorage.removeItem(PKCE);
  } catch {}
  if (!saved.verifier || saved.state !== state) throw new Error("The login took too long or came from somewhere else. Please try again.");
  const r = await fetch(`https://${auth.domain}/oauth2/token`, {
    method: "POST",
    headers: { "content-type": "application/x-www-form-urlencoded" },
    body: new URLSearchParams({ grant_type: "authorization_code", client_id: auth.clientId, code, redirect_uri: back(), code_verifier: saved.verifier }),
  });
  const t = await r.json().catch(() => ({}));
  if (!r.ok || !t.id_token) throw new Error("The login did not finish. Please try again.");
  save({ idToken: t.id_token, accessToken: t.access_token, refreshToken: t.refresh_token, expires: Date.now() + t.expires_in * 1000 });
  return currentUser();
}
