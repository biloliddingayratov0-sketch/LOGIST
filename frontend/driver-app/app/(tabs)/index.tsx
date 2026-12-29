import { router } from "expo-router";
import { Text, View } from "react-native";
import { useAuth } from "../../lib/auth";
import { Button, Message, Screen, STATUS, styles, useData } from "../../lib/ui";

export default function Home() {
  const { user } = useAuth();
  const { data, error, loading, reload } = useData("/deliveries/?page_size=100");
  const active = data?.results.find((d: any) => !["DELIVERED", "CANCELLED"].includes(d.status));
  return (
    <Screen onRefresh={reload} refreshing={loading}>
      <Text style={styles.title}>Salom, {user?.full_name || user?.email}</Text>
      <Message text={error} />
      {!data && !error && <Text style={styles.muted}>Yuklanmoqda...</Text>}
      {active ? (
        <View style={styles.card}>
          <Text style={styles.muted}>Faol buyurtma · {STATUS[active.status]}</Text>
          <Text style={styles.title}>№ {active.order_detail.number}</Text>
          <Text style={styles.text}>{active.order_detail.destination_address}</Text>
          <Button title="Ochish" onPress={() => router.push(`/delivery/${active.id}`)} />
        </View>
      ) : data && <Text style={styles.muted}>Faol buyurtma yo'q.</Text>}
    </Screen>
  );
}
