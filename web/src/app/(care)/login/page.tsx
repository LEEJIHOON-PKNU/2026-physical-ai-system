import { redirect } from "next/navigation";
import { currentMember } from "@/server/auth";
import { LoginForm } from "@/components/care/LoginForm";

export default async function LoginPage() {
  if (await currentMember()) redirect("/");
  return <LoginForm />;
}
