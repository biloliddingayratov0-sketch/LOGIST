import * as Location from "expo-location";
import { useLocalSearchParams } from "expo-router";
import { useEffect, useState } from "react";
import { Alert, AppState, Linking, Switch, Text, View } from "react-native";
import { useAuth } from "../../lib/auth";
import { Button, Message, Screen, STATUS, styles, useData } from "../../lib/ui";

const NEXT: Record<string, [string, string]> = {
  ASSIGNED: ["PICKED_UP", "Yukni oldim"],
  PICKED_UP: ["IN_TRANSIT", "Yo'lga chiqdim"],
  IN_TRANSIT: ["DELIVERED", "Yetkazdim"],
};

export default function Delivery() {
  const { id } = useLocalSearchParams<{ id: string }>();
  const { api } = useAuth();
  const { data, error, loading, reload } = useData(`/deliveries/${id}/`);
  const [busy, setBusy] = useState(false);
  const [message, setMessage] = useState("");
  const [share, setShare] = useState(false);
  const [gps, setGps] = useState("");
  const active = data?.status === "PICKED_UP" || data?.status === "IN_TRANSIT";

  // GPS faqat: kalit yoqilgan, yetkazish faol va shu ekran ochiq bo'lsa.
  useEffect(() => {
    if (!share || !active) return;
    let watch: Location.LocationSubscription | undefined;
    let stopped = false;
    (async () => {
      const permission = await Location.requestForegroundPermissionsAsync();
      if (!permission.granted) {
        setShare(false);
        setGps("Ruxsat berilmadi. Qolgan funksiyalar ishlayveradi.");
        return;
      }
      setGps("Joylashuv aniqlanmoqda...");
      const subscription = await Location.watchPositionAsync(
        { accuracy: Location.Accuracy.High, timeInterval: 15000, distanceInterval: 25 },
        ({ coords, timestamp }) => {
          api("/tracking/", { delivery: Number(id), latitude: coords.latitude.toFixed(6), longitude: coords.longitude.toFixed(6), recorded_at: new Date(timestamp).toISOString() })
            .then(() => setGps(`Yuborildi: ${new Date().toLocaleTimeString()}`))
            .catch((e: Error) => setGps(e.message));
        },
      );
      if (stopped) subscription.remove();
      else watch = subscription;
    })().catch((e: Error) => setGps(e.message));
    return () => { stopped = true; watch?.remove(); };
  }, [share, active, id]);

  // Sozlamalarda ruxsat bekor qilingan bo'lsa, ilovaga qaytishda kuzatuv to'xtaydi.
  useEffect(() => {
    const listener = AppState.addEventListener("change", async (state) => {
      if (state !== "active") return;
      if (!(await Location.getForegroundPermissionsAsync()).granted) {
        setShare(false);
        setGps("Joylashuv ruxsati bekor qilingan.");
      }
    });
    return () => listener.remove();
  }, []);

  async function move(status: string) {
    setBusy(true);
    setMessage("");
    try {
      await api(`/deliveries/${id}/status/`, { status });
      await reload();
    } catch (e) {
      setMessage((e as Error).message);
    }
    setBusy(false);
  }
  const map = (address: string) =>
    Linking.openURL(`https://www.google.com/maps/dir/?api=1&destination=${encodeURIComponent(address)}`).catch(() => setMessage("Xarita ochilmadi."));

  if (!data) return <Screen onRefresh={reload} refreshing={loading}><Message text={error} /><Text style={styles.muted}>Yuklanmoqda...</Text></Screen>;
  const order = data.order_detail;
  const next = NEXT[data.status];
  return (
    <Screen onRefresh={reload} refreshing={loading}>
      <View style={styles.card}>
        <Text style={styles.title}>№ {order.number} · {STATUS[data.status]}</Text>
        <Text style={styles.text}>Mijoz: {order.customer_name}</Text>
        <Text style={styles.text}>Olish: {order.pickup_address}</Text>
        <Text style={styles.text}>Yetkazish: {order.destination_address}</Text>
        {!!order.cargo_description && <Text style={styles.text}>Yuk: {order.cargo_description}</Text>}
        {!!order.deadline && <Text style={styles.text}>Muddat: {new Date(order.deadline).toLocaleString()}</Text>}
        <Text style={styles.muted}>{order.weight_kg} kg · {data.vehicle_label}</Text>
      </View>
      <Message text={error || message} />
      {next && <Button title="Xaritada ko'rish" onPress={() => map(data.status === "ASSIGNED" ? order.pickup_address : order.destination_address)} />}
      {active && (
        <View style={[styles.card, { flexDirection: "row", alignItems: "center", justifyContent: "space-between" }]}>
          <View style={{ flex: 1 }}>
            <Text style={styles.text}>Joylashuvni ulashish</Text>
            <Text style={styles.muted}>{gps || "Faqat shu ekran ochiqligida yuboriladi"}</Text>
          </View>
          <Switch value={share} onValueChange={(v) => { setShare(v); setGps(""); }} />
        </View>
      )}
      {next && <Button title={next[1]} disabled={busy} onPress={() => Alert.alert(next[1], "Holatni yangilaysizmi?", [{ text: "Yo'q" }, { text: "Ha", onPress: () => move(next[0]) }])} />}
      <Text style={styles.title}>Tarix</Text>
      {data.history.map((h: any) => (
        <Text key={h.created_at} style={styles.muted}>{new Date(h.created_at).toLocaleString()} · {STATUS[h.status]}</Text>
      ))}
    </Screen>
  );
}
