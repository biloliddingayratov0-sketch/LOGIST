import { router } from "expo-router";
import { Pressable, Text } from "react-native";
import { Message, Screen, STATUS, styles, useData } from "./ui";

export default function DeliveryList({ history }: { history?: boolean }) {
  const { data, error, loading, reload } = useData("/deliveries/?page_size=100");
  const rows = data?.results.filter((d: any) => ["DELIVERED", "CANCELLED"].includes(d.status) === !!history);
  return (
    <Screen onRefresh={reload} refreshing={loading}>
      <Message text={error} />
      {!data && !error && <Text style={styles.muted}>Yuklanmoqda...</Text>}
      {rows?.length === 0 && <Text style={styles.muted}>Hozircha buyurtma yo'q.</Text>}
      {rows?.map((d: any) => (
        <Pressable key={d.id} style={styles.card} onPress={() => router.push(`/delivery/${d.id}`)}>
          <Text style={styles.title}>№ {d.order_detail.number}</Text>
          <Text style={styles.text}>{d.order_detail.destination_address}</Text>
          <Text style={styles.muted}>{STATUS[d.status]}</Text>
        </Pressable>
      ))}
    </Screen>
  );
}
