import type { Metadata } from "next";
import { serverApi } from "@/lib/server";
import type { Store } from "@/lib/types";
import { PolicyPage, policyTitle } from "@/components/PolicyPage";

export const dynamic = "force-dynamic";
export const metadata: Metadata = { title: policyTitle("privacidade") };

export default async function Page() {
  return <PolicyPage slug="privacidade" s={await serverApi<Store>("/public/store")} />;
}
