type ReferenceStandardSectionProps = {
  language?: string
}

export function ReferenceStandardSection({ language = "fr" }: ReferenceStandardSectionProps) {
  const isFr = language === "fr"

  return (
    <section className="rounded-3xl border border-slate-200 bg-white p-5 shadow-sm sm:p-6">
      <div className="flex flex-col gap-4 lg:flex-row lg:items-center lg:justify-between">
        <div>
          <p className="text-xs font-black uppercase tracking-[0.18em] text-slate-500">
            {isFr ? "RÉFÉRENCES PRINCIPALES" : "MAIN REFERENCES"}
          </p>
          <h2 className="mt-3 text-2xl font-black tracking-tight text-slate-950">
            {isFr ? "Références principales câble BT" : "Main LV cable references"}
          </h2>
        </div>

        <div className="flex flex-wrap gap-2 lg:justify-end">
          <span className="rounded-full border border-slate-200 bg-slate-50 px-4 py-2 text-xs font-bold text-slate-700">
            IEC 60364-5-52
          </span>
          <span className="rounded-full border border-slate-200 bg-slate-50 px-4 py-2 text-xs font-bold text-slate-700">
            NF C 15-100
          </span>
        </div>
      </div>
    </section>
  )
}
