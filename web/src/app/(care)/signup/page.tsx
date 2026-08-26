import { redirect } from "next/navigation";
import { currentMember } from "@/server/auth";
import { SignupWizard } from "@/components/care/SignupWizard";

export default async function SignupPage() {
  if (await currentMember()) redirect("/account");
  return <SignupWizard />;
}
