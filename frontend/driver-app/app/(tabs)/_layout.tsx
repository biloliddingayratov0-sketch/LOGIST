import { Tabs } from "expo-router";
import { colors } from "../../lib/ui";

export default function TabLayout() {
  return (
    <Tabs screenOptions={{
      headerStyle: { backgroundColor: colors.card }, headerTintColor: colors.text,
      tabBarStyle: { backgroundColor: colors.card }, tabBarActiveTintColor: "#60a5fa",
      tabBarIcon: () => null, tabBarIconStyle: { display: "none" }, tabBarLabelStyle: { fontSize: 12 },
    }}>
      <Tabs.Screen name="index" options={{ title: "Asosiy" }} />
      <Tabs.Screen name="orders" options={{ title: "Buyurtmalar" }} />
      <Tabs.Screen name="history" options={{ title: "Tarix" }} />
      <Tabs.Screen name="notifications" options={{ title: "Xabarlar" }} />
      <Tabs.Screen name="profile" options={{ title: "Profil" }} />
    </Tabs>
  );
}
