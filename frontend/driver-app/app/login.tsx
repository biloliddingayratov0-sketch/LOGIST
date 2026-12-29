import { useState } from "react";
import { Text } from "react-native";
import { useAuth } from "../lib/auth";
import { Button, Input, Message, Screen, styles } from "../lib/ui";

export default function Login() {
  const { login, forgot } = useAuth();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [message, setMessage] = useState("");
  const [busy, setBusy] = useState(false);
  async function run(task: () => Promise<void>) {
    setBusy(true);
    setMessage("");
    try { await task(); } catch (e) { setMessage((e as Error).message); }
    setBusy(false);
  }
  return (
    <Screen>
      <Text style={[styles.title, { marginTop: 100 }]}>LOGIX · Driver</Text>
      <Input placeholder="Email" keyboardType="email-address" value={email} onChangeText={setEmail} />
      <Input placeholder="Parol" secureTextEntry value={password} onChangeText={setPassword} />
      <Button title="Kirish" disabled={busy} onPress={() => run(() => login(email, password))} />
      <Button title="Parolni unutdim" disabled={busy || !email} onPress={() => run(async () => { await forgot(email); setMessage("Email mavjud bo'lsa, havola yuborildi."); })} />
      <Message text={message} />
    </Screen>
  );
}
