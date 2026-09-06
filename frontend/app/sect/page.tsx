import { SectionPage } from "@/components/section-page";

export default function SectPage() {
	return <SectionPage kind="sect" eyebrow="Living sect" title="The Quiet Mountain Sect" description="Momentum, tradition, and the slow shape of a shared identity." items={[{ label: "Momentum", value: "72% · Flourishing", detail: "The sect has gathered strength since yesterday." }, { label: "Evolution", value: "The Listening Tradition", detail: "Patient scholarship is becoming part of the sect's public history.", href: "/sect/evolution" }, { label: "Decisions", value: "Choose today's attention", detail: "Spend Momentum on a meaningful sect direction.", href: "/decisions" }]} />;
}
