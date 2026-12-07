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

export function signOut() {
  save(null);
}
