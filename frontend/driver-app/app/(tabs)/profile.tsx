import { useState } from "react";
import { Linking, Text, View } from "react-native";
import { useAuth } from "../../lib/auth";
import { Button, Input, Message, Screen, styles, useData } from "../../lib/ui";

export default function Profile() {
  const { user, api, logout } = useAuth();
  const { data, error } = useData("/drivers/");
  const [oldPassword, setOld] = useState("");
  const [password, setPassword] = useState("");
  const [message, setMessage] = useState("");
  const driver = data?.results[0];
  async function change() {
    try {
      await api("/auth/password/change/", { old_password: oldPassword, password });
      await logout();
    } catch (e) {
      setMessage((e as Error).message);
    }
  }
  return (
    <Screen>
      <View style={styles.card}>
        <Text style={styles.title}>{user?.full_name || "Haydovchi"}</Text>
        <Text style={styles.text}>{user?.email}</Text>
        {driver && <Text style={styles.muted}>Guvohnoma: {driver.license_number} · Tel: {driver.phone}</Text>}
        {data && !driver && <Text style={styles.muted}>Haydovchi profili hali yaratilmagan.</Text>}
      </View>
      <Message text={error} />
      <Text selectable style={{ color: "#fcd34d" }}>{message}</Text>
      <Button title="Telegramni ulash" onPress={() => api("/telegram/code/", {}).then((r) => setMessage(`Botga 5 daqiqa ichida yuboring: /start ${r.code}`)).catch((e) => setMessage(e.message))} />
      <Text style={styles.title}>Sozlamalar</Text>
      <Input placeholder="Joriy parol" secureTextEntry value={oldPassword} onChangeText={setOld} />
      <Input placeholder="Yangi parol" secureTextEntry value={password} onChangeText={setPassword} />
      <Button title="Parolni almashtirish" disabled={!oldPassword || !password} onPress={change} />
      <Button title="Joylashuv ruxsatini sozlash" onPress={() => Linking.openSettings()} />
      <Button title="Chiqish" onPress={logout} />
    </Screen>
  );
}
