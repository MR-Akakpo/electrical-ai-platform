export function ProtectionIccSourceStatus() {
  return (
    <section className="rounded-3xl border border-amber-200 bg-amber-50/70 p-5 shadow-sm sm:p-6">
      <div className="flex flex-col gap-4 lg:flex-row lg:items-start lg:justify-between">
        <div>
          <p className="text-xs font-black uppercase tracking-[0.18em] text-amber-700">
            DONNÉES SOURCE / ICC
          </p>
          <h2 className="mt-2 text-xl font-black tracking-tight text-slate-950">
            Données de court-circuit à finaliser ici
          </h2>
          <p className="mt-2 max-w-4xl text-sm leading-6 text-slate-700">
            La source électrique, l’Icc minimale en bout de circuit et la durée de coupure sont utilisées dans l’onglet Protection pour valider le déclenchement, le pouvoir de coupure et la coordination câble/protection.
          </p>
        </div>

        <span className="inline-flex w-fit rounded-full bg-amber-600 px-4 py-2 text-xs font-black uppercase tracking-[0.08em] text-white">
          À finaliser dans Protection
        </span>
      </div>
    </section>
  )
}
