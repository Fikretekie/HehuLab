import AuthForm from "../../../components/AuthForm";

export const metadata = { title: "Log in: HehuLab Studio" };

export default function StudioLogIn() {
  return <AuthForm mode="login" area="studio" />;
}
