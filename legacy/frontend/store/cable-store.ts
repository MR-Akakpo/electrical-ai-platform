import { create } from "zustand"

import {

  CableSizingResponse

} from "@/types/cable"


interface CableStore {

  result: CableSizingResponse | null

  setResult: (
    result: CableSizingResponse
  ) => void
}


export const useCableStore = create<CableStore>(

  (set) => ({

    result: null,

    setResult: (result) =>

      set({
        result
      })
  })
)