"use client";
import { createContext, useContext } from "react";

/** Quem está no painel: a Cidade Loja (loja da plataforma) ou uma loja parceira. O menu e as telas mudam conforme isso. */
export interface Me { platform: boolean; store: string }
export const MeContext = createContext<Me>({ platform: true, store: "" });
export const useMe = () => useContext(MeContext);
