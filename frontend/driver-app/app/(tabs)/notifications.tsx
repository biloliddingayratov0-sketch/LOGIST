import { useState } from "react";
import { Pressable, Text } from "react-native";
import { useAuth } from "../../lib/auth";
import { Button, Message, Screen, styles, useData } from "../../lib/ui";

export default function Notifications() {
  const { api } = useAuth();
  const { data, error, loading, reload } = useData("/notifications/");
  const [failed, setFailed] = useState("");
  return (
    <Screen onRefresh={reload} refreshing={loading}>
      <Message text={error || failed} />
      <Button title="Barchasini o'qilgan qilish" onPress={() => api("/notifications/read-all/", {}).then(reload).catch((e) => setFailed(e.message))} />
      {data?.results.length === 0 && <Text style={styles.muted}>Xabar yo'q.</Text>}
      {data?.results.map((n: any) => (
        <Pressable key={n.id} style={[styles.card, n.is_read && { opacity: 0.6 }]}
          onPress={() => api(`/notifications/${n.id}/`, { is_read: true }, "PATCH").then(reload).catch((e) => setFailed(e.message))}>
          <Text style={styles.text}>{n.message}</Text>
          <Text style={styles.muted}>{n.is_read ? "O'qilgan" : "Bosib o'qilgan deb belgilang"}</Text>
        </Pressable>
      ))}
    </Screen>
  );
}
