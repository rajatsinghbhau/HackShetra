"use client";

import React from "react";
import { AppProvider, useApp } from "@/context/AppContext";
import { ShellLayout } from "@/components/ShellLayout";
import { VoiceDrawer } from "@/components/VoiceDrawer";
import { HomeScreen } from "@/components/screens/HomeScreen";
import { CropCheckScreen } from "@/components/screens/CropCheckScreen";
import { SoilCheckScreen } from "@/components/screens/SoilCheckScreen";
import { ScanScreen } from "@/components/screens/ScanScreen";
import { ConfirmProductScreen } from "@/components/screens/ConfirmProductScreen";
import { VerifyUseScreen } from "@/components/screens/VerifyUseScreen";
import { DosageScreen } from "@/components/screens/DosageScreen";
import { ProtectionScreen } from "@/components/screens/ProtectionScreen";
import { HistoryScreen } from "@/components/screens/HistoryScreen";
import { PassportScreen } from "@/components/screens/PassportScreen";
import { LibraryScreen } from "@/components/screens/LibraryScreen";
import { SettingsScreen } from "@/components/screens/SettingsScreen";

function ScreenRouter() {
  const { screen } = useApp();

  switch (screen) {
    case "home":
      return <HomeScreen />;
    case "crop-check":
      return <CropCheckScreen />;
    case "soil-check":
      return <SoilCheckScreen />;
    case "scan":
      return <ScanScreen />;
    case "confirm":
      return <ConfirmProductScreen />;
    case "verify":
      return <VerifyUseScreen />;
    case "dosage":
      return <DosageScreen />;
    case "protection":
      return <ProtectionScreen />;
    case "history":
      return <HistoryScreen />;
    case "passport":
      return <PassportScreen />;
    case "library":
      return <LibraryScreen />;
    case "settings":
      return <SettingsScreen />;
    default:
      return <HomeScreen />;
  }
}

export default function KrishiKavachPage() {
  return (
    <AppProvider>
      <ShellLayout>
        <ScreenRouter />
      </ShellLayout>
      <VoiceDrawer />
    </AppProvider>
  );
}
