import { redirect } from 'next/navigation'

export default function Home() {
  // Directly redirect to datasets for MVP
  redirect('/dashboard/datasets');
}
