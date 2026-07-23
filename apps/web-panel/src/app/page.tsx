import { redirect } from "next/navigation";

export default function Home() {
  // Oturum varsa middleware /orders'a birakir; yoksa /login'e yonlendirir.
  redirect("/orders");
}
