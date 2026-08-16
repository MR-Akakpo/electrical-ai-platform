export function ProtectionSourceIccCard() {
  return (
    <section className="rounded-[30px] border border-amber-200 bg-amber-50 p-5 shadow-sm lg:p-6">
      <div className="flex flex-col gap-4 lg:flex-row lg:items-start lg:justify-between">
        <div className="max-w-4xl">
          <p className="text-xs font-black uppercase tracking-[0.18em] text-amber-700">
            DONNÉES SOURCE / ICC
          </p>
          <h2 className="mt-2 text-2xl font-black tracking-tight text-slate-950">
            Préparation du calcul de protection
          </h2>
          <p className="mt-3 text-sm leading-6 text-amber-950">
            Renseigner ou vérifier la source électrique, l’Icc minimale en bout de circuit,
            le pouvoir de coupure et les données de déclenchement pour finaliser la
            vérification de la protection associée au câble.
          </p>
        </div>

        <span className="inline-flex w-fit rounded-full bg-amber-700 px-4 py-2 text-xs font-black text-white">
          À compléter ici
        </span>
      </div>

      <div className="mt-5 grid gap-3 md:grid-cols-3">
        <article className="rounded-2xl border border-amber-200 bg-white/80 p-4">
          <p className="text-[11px] font-black uppercase tracking-[0.14em] text-amber-700">
            Source électrique
          </p>
          <p className="mt-2 text-sm font-semibold leading-6 text-slate-800">
            Type de source, puissance assignée, tension, uk % et régime de neutre.
          </p>
        </article>

        <article className="rounded-2xl border border-amber-200 bg-white/80 p-4">
          <p className="text-[11px] font-black uppercase tracking-[0.14em] text-amber-700">
            Icc minimale
          </p>
          <p className="mt-2 text-sm font-semibold leading-6 text-slate-800">
            Valeur calculée ou justifiée pour contrôler le déclenchement au point défavorable.
          </p>
        </article>

        <article className="rounded-2xl border border-amber-200 bg-white/80 p-4">
          <p className="text-[11px] font-black uppercase tracking-[0.14em] text-amber-700">
            Coupure et coordination
          </p>
          <p className="mt-2 text-sm font-semibold leading-6 text-slate-800">
            Courbe, réglages, temps de coupure, pouvoir de coupure et compatibilité Ib/In/Iz.
          </p>
        </article>
      </div>
    </section>
  )
}
