<?xml version="1.0" encoding="utf-8"?>
<!DOCTYPE eagle SYSTEM "eagle.dtd">
<eagle version="9.6.2">
<drawing>
<settings><setting alwaysvectorfont="no"/><setting verticaltext="up"/></settings>
<grid distance="1" unitdist="mm" unit="mm" style="lines" multiple="1" display="yes" altdistance="0.1" altunitdist="mm" altunit="mm"/>
<layers>
<layer number="1" name="Top" color="4" fill="1" visible="yes" active="yes"/>
<layer number="16" name="Bottom" color="1" fill="1" visible="yes" active="yes"/>
<layer number="17" name="Pads" color="2" fill="1" visible="yes" active="yes"/>
<layer number="18" name="Vias" color="2" fill="1" visible="yes" active="yes"/>
<layer number="19" name="Unrouted" color="6" fill="1" visible="yes" active="yes"/>
<layer number="20" name="Dimension" color="15" fill="1" visible="yes" active="yes"/>
<layer number="21" name="tPlace" color="7" fill="1" visible="yes" active="yes"/>
<layer number="22" name="bPlace" color="7" fill="1" visible="yes" active="yes"/>
<layer number="23" name="tOrigins" color="15" fill="1" visible="yes" active="yes"/>
<layer number="24" name="bOrigins" color="15" fill="1" visible="yes" active="yes"/>
<layer number="25" name="tNames" color="7" fill="1" visible="yes" active="yes"/>
<layer number="26" name="bNames" color="7" fill="1" visible="yes" active="yes"/>
<layer number="27" name="tValues" color="7" fill="1" visible="yes" active="yes"/>
<layer number="28" name="bValues" color="7" fill="1" visible="yes" active="yes"/>
<layer number="29" name="tStop" color="7" fill="3" visible="yes" active="yes"/>
<layer number="30" name="bStop" color="7" fill="6" visible="yes" active="yes"/>
<layer number="31" name="tCream" color="7" fill="4" visible="yes" active="yes"/>
<layer number="32" name="bCream" color="7" fill="5" visible="yes" active="yes"/>
<layer number="39" name="tKeepout" color="4" fill="11" visible="yes" active="yes"/>
<layer number="40" name="bKeepout" color="1" fill="11" visible="yes" active="yes"/>
<layer number="41" name="tRestrict" color="4" fill="10" visible="yes" active="yes"/>
<layer number="42" name="bRestrict" color="1" fill="10" visible="yes" active="yes"/>
<layer number="43" name="vRestrict" color="12" fill="10" visible="yes" active="yes"/>
<layer number="44" name="Drills" color="7" fill="1" visible="yes" active="yes"/>
<layer number="45" name="Holes" color="7" fill="1" visible="yes" active="yes"/>
<layer number="46" name="Milling" color="3" fill="1" visible="yes" active="yes"/>
<layer number="47" name="Measures" color="7" fill="1" visible="yes" active="yes"/>
<layer number="48" name="Document" color="7" fill="1" visible="yes" active="yes"/>
<layer number="49" name="Reference" color="7" fill="1" visible="yes" active="yes"/>
<layer number="51" name="tDocu" color="7" fill="1" visible="yes" active="yes"/>
<layer number="52" name="bDocu" color="7" fill="1" visible="yes" active="yes"/>
<layer number="91" name="Nets" color="2" fill="1" visible="yes" active="yes"/>
<layer number="92" name="Busses" color="1" fill="1" visible="yes" active="yes"/>
<layer number="93" name="Pins" color="2" fill="1" visible="yes" active="yes"/>
<layer number="94" name="Symbols" color="4" fill="1" visible="yes" active="yes"/>
<layer number="95" name="Names" color="7" fill="1" visible="yes" active="yes"/>
<layer number="96" name="Values" color="7" fill="1" visible="yes" active="yes"/>
<layer number="97" name="Info" color="7" fill="1" visible="yes" active="yes"/>
<layer number="98" name="Guide" color="6" fill="1" visible="yes" active="yes"/>
</layers>
<schematic xreflabel="%F%N/%S.%C%R" xrefpart="/%S.%C%R">
<libraries><library name="csi_node"><packages><package name="C1206">
<smd name="1" x="-1.55" y="0" dx="1.5" dy="1.8" layer="1"/>
<smd name="2" x="1.55" y="0" dx="1.5" dy="1.8" layer="1"/>
<text x="-2.4" y="1.65" size="1" layer="25">&gt;NAME</text>
<text x="-2.4" y="-2.65" size="1" layer="27">&gt;VALUE</text>
</package>
<package name="F1812">
<smd name="1" x="-2.1" y="0" dx="1.5" dy="3.2" layer="1"/>
<smd name="2" x="2.1" y="0" dx="1.5" dy="3.2" layer="1"/>
<text x="-3.1" y="2.45" size="1" layer="25">&gt;NAME</text>
<text x="-3.1" y="-3.45" size="1" layer="27">&gt;VALUE</text>
</package>
<package name="HDR-1X2-254">
<pad name="1" x="0" y="1.27" drill="1" diameter="1.7" shape="square"/>
<pad name="2" x="0" y="-1.27" drill="1" diameter="1.7" shape="round"/>
<text x="-1.27" y="2.94" size="1" layer="25">&gt;NAME</text>
<text x="-1.27" y="-3.94" size="1" layer="27">&gt;VALUE</text>
</package>
<package name="HDR-1X7-254">
<pad name="1" x="-7.62" y="0" drill="1" diameter="1.7" shape="square"/>
<pad name="2" x="-5.08" y="0" drill="1" diameter="1.7" shape="round"/>
<pad name="3" x="-2.54" y="0" drill="1" diameter="1.7" shape="round"/>
<pad name="4" x="0" y="0" drill="1" diameter="1.7" shape="round"/>
<pad name="5" x="2.54" y="0" drill="1" diameter="1.7" shape="round"/>
<pad name="6" x="5.08" y="0" drill="1" diameter="1.7" shape="round"/>
<pad name="7" x="7.62" y="0" drill="1" diameter="1.7" shape="round"/>
<text x="-9" y="1.7" size="1" layer="25">&gt;NAME</text>
<text x="-9" y="-2.7" size="1" layer="27">&gt;VALUE</text>
</package>
<package name="HOLDER-18650-SMT-BB521">
<wire x1="-37.5" y1="10.35" x2="37.5" y2="10.35" width="0.15" layer="21"/>
<wire x1="-37.5" y1="-10.35" x2="37.5" y2="-10.35" width="0.15" layer="21"/>
<wire x1="-38.55" y1="5.2" x2="-38.55" y2="10.35" width="0.15" layer="21"/>
<wire x1="-38.55" y1="-5.2" x2="-38.55" y2="-10.35" width="0.15" layer="21"/>
<wire x1="38.55" y1="5.2" x2="38.55" y2="10.35" width="0.15" layer="21"/>
<wire x1="38.55" y1="-5.2" x2="38.55" y2="-10.35" width="0.15" layer="21"/>
<smd name="+" x="-40" y="0" dx="6" dy="9" layer="1"/>
<smd name="-" x="40" y="0" dx="6" dy="9" layer="1"/>
<text x="-44.1" y="10.75" size="1" layer="25">&gt;NAME</text>
<text x="-44.1" y="-11.75" size="1" layer="27">&gt;VALUE</text>
</package>
<package name="L5050">
<wire x1="-3.3" y1="2.75" x2="3.3" y2="2.75" width="0.15" layer="21"/>
<wire x1="-3.3" y1="-2.75" x2="3.3" y2="-2.75" width="0.15" layer="21"/>
<smd name="1" x="-2" y="0" dx="1.8" dy="4.6" layer="1"/>
<smd name="2" x="2" y="0" dx="1.8" dy="4.6" layer="1"/>
<text x="-3.3" y="3.15" size="1" layer="25">&gt;NAME</text>
<text x="-3.3" y="-4.15" size="1" layer="27">&gt;VALUE</text>
</package>
<package name="LD2410C-P">
<wire x1="-11" y1="-14.8" x2="11" y2="-14.8" width="0.15" layer="21"/>
<wire x1="11" y1="-14.8" x2="11" y2="1.2" width="0.15" layer="21"/>
<wire x1="11" y1="1.2" x2="-11" y2="1.2" width="0.15" layer="21"/>
<wire x1="-11" y1="1.2" x2="-11" y2="-14.8" width="0.15" layer="21"/>
<wire x1="-11" y1="-14.8" x2="-9" y2="-14.8" width="0.15" layer="21"/>
<pad name="TX" x="-2.54" y="0" drill="0.7" diameter="1.05" shape="square"/>
<pad name="RX" x="-1.27" y="0" drill="0.7" diameter="1.05" shape="round"/>
<pad name="OUT" x="0" y="0" drill="0.7" diameter="1.05" shape="round"/>
<pad name="GND" x="1.27" y="0" drill="0.7" diameter="1.05" shape="round"/>
<pad name="VCC" x="2.54" y="0" drill="0.7" diameter="1.05" shape="round"/>
<text x="-11" y="1.6" size="1" layer="25">&gt;NAME</text>
<text x="-11" y="-16.2" size="1" layer="27">&gt;VALUE</text>
</package>
<package name="LED0805">
<wire x1="1.9" y1="0.9" x2="1.9" y2="-0.9" width="0.15" layer="21"/>
<smd name="A" x="-0.95" y="0" dx="1.2" dy="1.4" layer="1"/>
<smd name="K" x="0.95" y="0" dx="1.2" dy="1.4" layer="1"/>
<text x="-1.9" y="1.45" size="1" layer="25">&gt;NAME</text>
<text x="-1.9" y="-2.45" size="1" layer="27">&gt;VALUE</text>
</package>
<package name="R0805">
<smd name="1" x="-0.95" y="0" dx="1.2" dy="1.4" layer="1"/>
<smd name="2" x="0.95" y="0" dx="1.2" dy="1.4" layer="1"/>
<text x="-1.9" y="1.45" size="1" layer="25">&gt;NAME</text>
<text x="-1.9" y="-2.45" size="1" layer="27">&gt;VALUE</text>
</package>
<package name="SMA">
<wire x1="3.5" y1="-1" x2="3.5" y2="1" width="0.15" layer="21"/>
<smd name="A" x="-2.2" y="0" dx="2" dy="1.8" layer="1"/>
<smd name="K" x="2.2" y="0" dx="2" dy="1.8" layer="1"/>
<text x="-3.6" y="1.75" size="1" layer="25">&gt;NAME</text>
<text x="-3.6" y="-2.75" size="1" layer="27">&gt;VALUE</text>
</package>
<package name="SOP8">
<wire x1="-2.8" y1="-1.5" x2="-2.8" y2="1.5" width="0.15" layer="21"/>
<wire x1="2.8" y1="-1.5" x2="2.8" y2="1.5" width="0.15" layer="21"/>
<circle x="-3.4" y="-1.2" radius="0.22" width="0.15" layer="21"/>
<smd name="1" x="-1.905" y="-2.7" dx="0.6" dy="1.5" layer="1"/>
<smd name="2" x="-0.635" y="-2.7" dx="0.6" dy="1.5" layer="1"/>
<smd name="3" x="0.635" y="-2.7" dx="0.6" dy="1.5" layer="1"/>
<smd name="4" x="1.905" y="-2.7" dx="0.6" dy="1.5" layer="1"/>
<smd name="5" x="1.905" y="2.7" dx="0.6" dy="1.5" layer="1"/>
<smd name="6" x="0.635" y="2.7" dx="0.6" dy="1.5" layer="1"/>
<smd name="7" x="-0.635" y="2.7" dx="0.6" dy="1.5" layer="1"/>
<smd name="8" x="-1.905" y="2.7" dx="0.6" dy="1.5" layer="1"/>
<smd name="EP" x="0" y="0" dx="3" dy="2.3" layer="1"/>
<text x="-3" y="4" size="1" layer="25">&gt;NAME</text>
<text x="-3" y="-5" size="1" layer="27">&gt;VALUE</text>
</package>
<package name="SOT23">
<wire x1="2" y1="-1.6" x2="2" y2="1.6" width="0.15" layer="21"/>
<circle x="-2.5" y="-2.4" radius="0.22" width="0.15" layer="21"/>
<smd name="G" x="-0.95" y="-1.1" dx="1.1" dy="1.5" layer="1"/>
<smd name="S" x="0.95" y="-1.1" dx="1.1" dy="1.5" layer="1"/>
<smd name="D" x="0" y="1.1" dx="1.1" dy="1.5" layer="1"/>
<text x="-2.5" y="2.3" size="1" layer="25">&gt;NAME</text>
<text x="-2.5" y="-3.8" size="1" layer="27">&gt;VALUE</text>
</package>
<package name="SOT23-6">
<circle x="-1.9" y="-1.9" radius="0.2" width="0.15" layer="21"/>
<smd name="SW" x="-0.95" y="-1.25" dx="0.65" dy="1.2" layer="1"/>
<smd name="GND" x="0" y="-1.25" dx="0.65" dy="1.2" layer="1"/>
<smd name="FB" x="0.95" y="-1.25" dx="0.65" dy="1.2" layer="1"/>
<smd name="EN" x="0.95" y="1.25" dx="0.65" dy="1.2" layer="1"/>
<smd name="VIN" x="0" y="1.25" dx="0.65" dy="1.2" layer="1"/>
<smd name="NC" x="-0.95" y="1.25" dx="0.65" dy="1.2" layer="1"/>
<text x="-1.8" y="2.4" size="1" layer="25">&gt;NAME</text>
<text x="-1.8" y="-3.9" size="1" layer="27">&gt;VALUE</text>
</package>
<package name="SW-TOGGLE-AT1D-2M3">
<wire x1="-2.9" y1="-4.2" x2="-2.9" y2="4.2" width="0.15" layer="21"/>
<wire x1="2.9" y1="-4.2" x2="2.9" y2="4.2" width="0.15" layer="21"/>
<pad name="1" x="0" y="2.54" drill="1.05" diameter="1.9" shape="square"/>
<pad name="2" x="0" y="0" drill="1.05" diameter="1.9" shape="round"/>
<pad name="3" x="0" y="-2.54" drill="1.05" diameter="1.9" shape="round"/>
<text x="-2.9" y="4.6" size="1" layer="25">&gt;NAME</text>
<text x="-2.9" y="-5.6" size="1" layer="27">&gt;VALUE</text>
</package>
<package name="XIAO-THT-2X7">
<wire x1="-8.9" y1="-10.5" x2="8.9" y2="-10.5" width="0.15" layer="21"/>
<wire x1="8.9" y1="-10.5" x2="8.9" y2="10.5" width="0.15" layer="21"/>
<wire x1="8.9" y1="10.5" x2="-8.9" y2="10.5" width="0.15" layer="21"/>
<wire x1="-8.9" y1="10.5" x2="-8.9" y2="-10.5" width="0.15" layer="21"/>
<wire x1="-3.5" y1="10.5" x2="-3.5" y2="12" width="0.15" layer="21"/>
<wire x1="3.5" y1="10.5" x2="3.5" y2="12" width="0.15" layer="21"/>
<wire x1="-3.5" y1="12" x2="3.5" y2="12" width="0.15" layer="21"/>
<wire x1="-2" y1="-10.5" x2="-2" y2="-11.8" width="0.15" layer="21"/>
<wire x1="2" y1="-10.5" x2="2" y2="-11.8" width="0.15" layer="21"/>
<wire x1="-2" y1="-11.8" x2="2" y2="-11.8" width="0.15" layer="21"/>
<pad name="D0" x="-7.625" y="7.62" drill="1" diameter="1.7" shape="square"/>
<pad name="D1" x="-7.625" y="5.08" drill="1" diameter="1.7" shape="round"/>
<pad name="D2" x="-7.625" y="2.54" drill="1" diameter="1.7" shape="round"/>
<pad name="D3" x="-7.625" y="0" drill="1" diameter="1.7" shape="round"/>
<pad name="D4" x="-7.625" y="-2.54" drill="1" diameter="1.7" shape="round"/>
<pad name="D5" x="-7.625" y="-5.08" drill="1" diameter="1.7" shape="round"/>
<pad name="D6" x="-7.625" y="-7.62" drill="1" diameter="1.7" shape="round"/>
<pad name="5V" x="7.625" y="7.62" drill="1" diameter="1.7" shape="round"/>
<pad name="GND" x="7.625" y="5.08" drill="1" diameter="1.7" shape="round"/>
<pad name="3V3" x="7.625" y="2.54" drill="1" diameter="1.7" shape="round"/>
<pad name="D10" x="7.625" y="0" drill="1" diameter="1.7" shape="round"/>
<pad name="D9" x="7.625" y="-2.54" drill="1" diameter="1.7" shape="round"/>
<pad name="D8" x="7.625" y="-5.08" drill="1" diameter="1.7" shape="round"/>
<pad name="D7" x="7.625" y="-7.62" drill="1" diameter="1.7" shape="round"/>
<text x="-8.9" y="12.4" size="1" layer="25">&gt;NAME</text>
<text x="-8.9" y="-13.2" size="1" layer="27">&gt;VALUE</text>
</package></packages><symbols><symbol name="C1206">
<wire x1="0" y1="-3.81" x2="12.7" y2="-3.81" width="0.254" layer="94"/>
<wire x1="12.7" y1="-3.81" x2="12.7" y2="3.81" width="0.254" layer="94"/>
<wire x1="12.7" y1="3.81" x2="0" y2="3.81" width="0.254" layer="94"/>
<wire x1="0" y1="3.81" x2="0" y2="-3.81" width="0.254" layer="94"/>
<text x="0" y="4.61" size="1.778" layer="95">&gt;NAME</text>
<text x="0" y="-6.41" size="1.778" layer="96">&gt;VALUE</text>
<pin name="1" x="-2.54" y="1.27" visible="pin" length="short" direction="pas"/>
<pin name="2" x="-2.54" y="-1.27" visible="pin" length="short" direction="pas"/>
</symbol>
<symbol name="F1812">
<wire x1="0" y1="-3.81" x2="12.7" y2="-3.81" width="0.254" layer="94"/>
<wire x1="12.7" y1="-3.81" x2="12.7" y2="3.81" width="0.254" layer="94"/>
<wire x1="12.7" y1="3.81" x2="0" y2="3.81" width="0.254" layer="94"/>
<wire x1="0" y1="3.81" x2="0" y2="-3.81" width="0.254" layer="94"/>
<text x="0" y="4.61" size="1.778" layer="95">&gt;NAME</text>
<text x="0" y="-6.41" size="1.778" layer="96">&gt;VALUE</text>
<pin name="1" x="-2.54" y="1.27" visible="pin" length="short" direction="pas"/>
<pin name="2" x="-2.54" y="-1.27" visible="pin" length="short" direction="pas"/>
</symbol>
<symbol name="HDR-1X2-254">
<wire x1="0" y1="-3.81" x2="12.7" y2="-3.81" width="0.254" layer="94"/>
<wire x1="12.7" y1="-3.81" x2="12.7" y2="3.81" width="0.254" layer="94"/>
<wire x1="12.7" y1="3.81" x2="0" y2="3.81" width="0.254" layer="94"/>
<wire x1="0" y1="3.81" x2="0" y2="-3.81" width="0.254" layer="94"/>
<text x="0" y="4.61" size="1.778" layer="95">&gt;NAME</text>
<text x="0" y="-6.41" size="1.778" layer="96">&gt;VALUE</text>
<pin name="1" x="-2.54" y="1.27" visible="pin" length="short" direction="pas"/>
<pin name="2" x="-2.54" y="-1.27" visible="pin" length="short" direction="pas"/>
</symbol>
<symbol name="HDR-1X7-254">
<wire x1="0" y1="-10.16" x2="17.78" y2="-10.16" width="0.254" layer="94"/>
<wire x1="17.78" y1="-10.16" x2="17.78" y2="10.16" width="0.254" layer="94"/>
<wire x1="17.78" y1="10.16" x2="0" y2="10.16" width="0.254" layer="94"/>
<wire x1="0" y1="10.16" x2="0" y2="-10.16" width="0.254" layer="94"/>
<text x="0" y="10.96" size="1.778" layer="95">&gt;NAME</text>
<text x="0" y="-12.76" size="1.778" layer="96">&gt;VALUE</text>
<pin name="1" x="-2.54" y="7.62" visible="pin" length="short" direction="pas"/>
<pin name="2" x="-2.54" y="5.08" visible="pin" length="short" direction="pas"/>
<pin name="3" x="-2.54" y="2.54" visible="pin" length="short" direction="pas"/>
<pin name="4" x="-2.54" y="0" visible="pin" length="short" direction="pas"/>
<pin name="5" x="-2.54" y="-2.54" visible="pin" length="short" direction="pas"/>
<pin name="6" x="-2.54" y="-5.08" visible="pin" length="short" direction="pas"/>
<pin name="7" x="-2.54" y="-7.62" visible="pin" length="short" direction="pas"/>
</symbol>
<symbol name="HOLDER-18650-SMT-BB521">
<wire x1="0" y1="-3.81" x2="12.7" y2="-3.81" width="0.254" layer="94"/>
<wire x1="12.7" y1="-3.81" x2="12.7" y2="3.81" width="0.254" layer="94"/>
<wire x1="12.7" y1="3.81" x2="0" y2="3.81" width="0.254" layer="94"/>
<wire x1="0" y1="3.81" x2="0" y2="-3.81" width="0.254" layer="94"/>
<text x="0" y="4.61" size="1.778" layer="95">&gt;NAME</text>
<text x="0" y="-6.41" size="1.778" layer="96">&gt;VALUE</text>
<pin name="+" x="-2.54" y="1.27" visible="pin" length="short" direction="pas"/>
<pin name="-" x="-2.54" y="-1.27" visible="pin" length="short" direction="pas"/>
</symbol>
<symbol name="L5050">
<wire x1="0" y1="-3.81" x2="12.7" y2="-3.81" width="0.254" layer="94"/>
<wire x1="12.7" y1="-3.81" x2="12.7" y2="3.81" width="0.254" layer="94"/>
<wire x1="12.7" y1="3.81" x2="0" y2="3.81" width="0.254" layer="94"/>
<wire x1="0" y1="3.81" x2="0" y2="-3.81" width="0.254" layer="94"/>
<text x="0" y="4.61" size="1.778" layer="95">&gt;NAME</text>
<text x="0" y="-6.41" size="1.778" layer="96">&gt;VALUE</text>
<pin name="1" x="-2.54" y="1.27" visible="pin" length="short" direction="pas"/>
<pin name="2" x="-2.54" y="-1.27" visible="pin" length="short" direction="pas"/>
</symbol>
<symbol name="LD2410C-P">
<wire x1="0" y1="-7.62" x2="17.78" y2="-7.62" width="0.254" layer="94"/>
<wire x1="17.78" y1="-7.62" x2="17.78" y2="7.62" width="0.254" layer="94"/>
<wire x1="17.78" y1="7.62" x2="0" y2="7.62" width="0.254" layer="94"/>
<wire x1="0" y1="7.62" x2="0" y2="-7.62" width="0.254" layer="94"/>
<text x="0" y="8.42" size="1.778" layer="95">&gt;NAME</text>
<text x="0" y="-10.22" size="1.778" layer="96">&gt;VALUE</text>
<pin name="TX" x="-2.54" y="5.08" visible="pin" length="short" direction="pas"/>
<pin name="RX" x="-2.54" y="2.54" visible="pin" length="short" direction="pas"/>
<pin name="OUT" x="-2.54" y="-0" visible="pin" length="short" direction="pas"/>
<pin name="GND" x="-2.54" y="-2.54" visible="pin" length="short" direction="pas"/>
<pin name="VCC" x="-2.54" y="-5.08" visible="pin" length="short" direction="pas"/>
</symbol>
<symbol name="LED0805">
<wire x1="0" y1="-3.81" x2="12.7" y2="-3.81" width="0.254" layer="94"/>
<wire x1="12.7" y1="-3.81" x2="12.7" y2="3.81" width="0.254" layer="94"/>
<wire x1="12.7" y1="3.81" x2="0" y2="3.81" width="0.254" layer="94"/>
<wire x1="0" y1="3.81" x2="0" y2="-3.81" width="0.254" layer="94"/>
<text x="0" y="4.61" size="1.778" layer="95">&gt;NAME</text>
<text x="0" y="-6.41" size="1.778" layer="96">&gt;VALUE</text>
<pin name="A" x="-2.54" y="1.27" visible="pin" length="short" direction="pas"/>
<pin name="K" x="-2.54" y="-1.27" visible="pin" length="short" direction="pas"/>
</symbol>
<symbol name="R0805">
<wire x1="0" y1="-3.81" x2="12.7" y2="-3.81" width="0.254" layer="94"/>
<wire x1="12.7" y1="-3.81" x2="12.7" y2="3.81" width="0.254" layer="94"/>
<wire x1="12.7" y1="3.81" x2="0" y2="3.81" width="0.254" layer="94"/>
<wire x1="0" y1="3.81" x2="0" y2="-3.81" width="0.254" layer="94"/>
<text x="0" y="4.61" size="1.778" layer="95">&gt;NAME</text>
<text x="0" y="-6.41" size="1.778" layer="96">&gt;VALUE</text>
<pin name="1" x="-2.54" y="1.27" visible="pin" length="short" direction="pas"/>
<pin name="2" x="-2.54" y="-1.27" visible="pin" length="short" direction="pas"/>
</symbol>
<symbol name="SMA">
<wire x1="0" y1="-3.81" x2="12.7" y2="-3.81" width="0.254" layer="94"/>
<wire x1="12.7" y1="-3.81" x2="12.7" y2="3.81" width="0.254" layer="94"/>
<wire x1="12.7" y1="3.81" x2="0" y2="3.81" width="0.254" layer="94"/>
<wire x1="0" y1="3.81" x2="0" y2="-3.81" width="0.254" layer="94"/>
<text x="0" y="4.61" size="1.778" layer="95">&gt;NAME</text>
<text x="0" y="-6.41" size="1.778" layer="96">&gt;VALUE</text>
<pin name="A" x="-2.54" y="1.27" visible="pin" length="short" direction="pas"/>
<pin name="K" x="-2.54" y="-1.27" visible="pin" length="short" direction="pas"/>
</symbol>
<symbol name="SOP8">
<wire x1="0" y1="-12.7" x2="17.78" y2="-12.7" width="0.254" layer="94"/>
<wire x1="17.78" y1="-12.7" x2="17.78" y2="12.7" width="0.254" layer="94"/>
<wire x1="17.78" y1="12.7" x2="0" y2="12.7" width="0.254" layer="94"/>
<wire x1="0" y1="12.7" x2="0" y2="-12.7" width="0.254" layer="94"/>
<text x="0" y="13.5" size="1.778" layer="95">&gt;NAME</text>
<text x="0" y="-15.3" size="1.778" layer="96">&gt;VALUE</text>
<pin name="1" x="-2.54" y="10.16" visible="pin" length="short" direction="pas"/>
<pin name="2" x="-2.54" y="7.62" visible="pin" length="short" direction="pas"/>
<pin name="3" x="-2.54" y="5.08" visible="pin" length="short" direction="pas"/>
<pin name="4" x="-2.54" y="2.54" visible="pin" length="short" direction="pas"/>
<pin name="5" x="-2.54" y="0" visible="pin" length="short" direction="pas"/>
<pin name="6" x="-2.54" y="-2.54" visible="pin" length="short" direction="pas"/>
<pin name="7" x="-2.54" y="-5.08" visible="pin" length="short" direction="pas"/>
<pin name="8" x="-2.54" y="-7.62" visible="pin" length="short" direction="pas"/>
<pin name="EP" x="-2.54" y="-10.16" visible="pin" length="short" direction="pas"/>
</symbol>
<symbol name="SOT23">
<wire x1="0" y1="-5.08" x2="12.7" y2="-5.08" width="0.254" layer="94"/>
<wire x1="12.7" y1="-5.08" x2="12.7" y2="5.08" width="0.254" layer="94"/>
<wire x1="12.7" y1="5.08" x2="0" y2="5.08" width="0.254" layer="94"/>
<wire x1="0" y1="5.08" x2="0" y2="-5.08" width="0.254" layer="94"/>
<text x="0" y="5.88" size="1.778" layer="95">&gt;NAME</text>
<text x="0" y="-7.68" size="1.778" layer="96">&gt;VALUE</text>
<pin name="G" x="-2.54" y="2.54" visible="pin" length="short" direction="pas"/>
<pin name="S" x="-2.54" y="0" visible="pin" length="short" direction="pas"/>
<pin name="D" x="-2.54" y="-2.54" visible="pin" length="short" direction="pas"/>
</symbol>
<symbol name="SOT23-6">
<wire x1="0" y1="-8.89" x2="17.78" y2="-8.89" width="0.254" layer="94"/>
<wire x1="17.78" y1="-8.89" x2="17.78" y2="8.89" width="0.254" layer="94"/>
<wire x1="17.78" y1="8.89" x2="0" y2="8.89" width="0.254" layer="94"/>
<wire x1="0" y1="8.89" x2="0" y2="-8.89" width="0.254" layer="94"/>
<text x="0" y="9.69" size="1.778" layer="95">&gt;NAME</text>
<text x="0" y="-11.49" size="1.778" layer="96">&gt;VALUE</text>
<pin name="SW" x="-2.54" y="6.35" visible="pin" length="short" direction="pas"/>
<pin name="GND" x="-2.54" y="3.81" visible="pin" length="short" direction="pas"/>
<pin name="FB" x="-2.54" y="1.27" visible="pin" length="short" direction="pas"/>
<pin name="EN" x="-2.54" y="-1.27" visible="pin" length="short" direction="pas"/>
<pin name="VIN" x="-2.54" y="-3.81" visible="pin" length="short" direction="pas"/>
<pin name="NC" x="-2.54" y="-6.35" visible="pin" length="short" direction="pas"/>
</symbol>
<symbol name="SW-TOGGLE-AT1D-2M3">
<wire x1="0" y1="-5.08" x2="12.7" y2="-5.08" width="0.254" layer="94"/>
<wire x1="12.7" y1="-5.08" x2="12.7" y2="5.08" width="0.254" layer="94"/>
<wire x1="12.7" y1="5.08" x2="0" y2="5.08" width="0.254" layer="94"/>
<wire x1="0" y1="5.08" x2="0" y2="-5.08" width="0.254" layer="94"/>
<text x="0" y="5.88" size="1.778" layer="95">&gt;NAME</text>
<text x="0" y="-7.68" size="1.778" layer="96">&gt;VALUE</text>
<pin name="1" x="-2.54" y="2.54" visible="pin" length="short" direction="pas"/>
<pin name="2" x="-2.54" y="0" visible="pin" length="short" direction="pas"/>
<pin name="3" x="-2.54" y="-2.54" visible="pin" length="short" direction="pas"/>
</symbol>
<symbol name="XIAO-THT-2X7">
<wire x1="0" y1="-19.05" x2="17.78" y2="-19.05" width="0.254" layer="94"/>
<wire x1="17.78" y1="-19.05" x2="17.78" y2="19.05" width="0.254" layer="94"/>
<wire x1="17.78" y1="19.05" x2="0" y2="19.05" width="0.254" layer="94"/>
<wire x1="0" y1="19.05" x2="0" y2="-19.05" width="0.254" layer="94"/>
<text x="0" y="19.85" size="1.778" layer="95">&gt;NAME</text>
<text x="0" y="-21.65" size="1.778" layer="96">&gt;VALUE</text>
<pin name="D0" x="-2.54" y="16.51" visible="pin" length="short" direction="pas"/>
<pin name="D1" x="-2.54" y="13.97" visible="pin" length="short" direction="pas"/>
<pin name="D2" x="-2.54" y="11.43" visible="pin" length="short" direction="pas"/>
<pin name="D3" x="-2.54" y="8.89" visible="pin" length="short" direction="pas"/>
<pin name="D4" x="-2.54" y="6.35" visible="pin" length="short" direction="pas"/>
<pin name="D5" x="-2.54" y="3.81" visible="pin" length="short" direction="pas"/>
<pin name="D6" x="-2.54" y="1.27" visible="pin" length="short" direction="pas"/>
<pin name="5V" x="-2.54" y="-1.27" visible="pin" length="short" direction="pas"/>
<pin name="GND" x="-2.54" y="-3.81" visible="pin" length="short" direction="pas"/>
<pin name="3V3" x="-2.54" y="-6.35" visible="pin" length="short" direction="pas"/>
<pin name="D10" x="-2.54" y="-8.89" visible="pin" length="short" direction="pas"/>
<pin name="D9" x="-2.54" y="-11.43" visible="pin" length="short" direction="pas"/>
<pin name="D8" x="-2.54" y="-13.97" visible="pin" length="short" direction="pas"/>
<pin name="D7" x="-2.54" y="-16.51" visible="pin" length="short" direction="pas"/>
</symbol></symbols><devicesets><deviceset name="C1206" prefix="U"><gates><gate name="G$1" symbol="C1206" x="0" y="0"/></gates><devices><device name="" package="C1206"><connects><connect gate="G$1" pin="1" pad="1"/>
<connect gate="G$1" pin="2" pad="2"/></connects><technologies><technology name=""/></technologies></device></devices></deviceset><deviceset name="F1812" prefix="U"><gates><gate name="G$1" symbol="F1812" x="0" y="0"/></gates><devices><device name="" package="F1812"><connects><connect gate="G$1" pin="1" pad="1"/>
<connect gate="G$1" pin="2" pad="2"/></connects><technologies><technology name=""/></technologies></device></devices></deviceset><deviceset name="HDR-1X2-254" prefix="U"><gates><gate name="G$1" symbol="HDR-1X2-254" x="0" y="0"/></gates><devices><device name="" package="HDR-1X2-254"><connects><connect gate="G$1" pin="1" pad="1"/>
<connect gate="G$1" pin="2" pad="2"/></connects><technologies><technology name=""/></technologies></device></devices></deviceset><deviceset name="HDR-1X7-254" prefix="U"><gates><gate name="G$1" symbol="HDR-1X7-254" x="0" y="0"/></gates><devices><device name="" package="HDR-1X7-254"><connects><connect gate="G$1" pin="1" pad="1"/>
<connect gate="G$1" pin="2" pad="2"/>
<connect gate="G$1" pin="3" pad="3"/>
<connect gate="G$1" pin="4" pad="4"/>
<connect gate="G$1" pin="5" pad="5"/>
<connect gate="G$1" pin="6" pad="6"/>
<connect gate="G$1" pin="7" pad="7"/></connects><technologies><technology name=""/></technologies></device></devices></deviceset><deviceset name="HOLDER-18650-SMT-BB521" prefix="U"><gates><gate name="G$1" symbol="HOLDER-18650-SMT-BB521" x="0" y="0"/></gates><devices><device name="" package="HOLDER-18650-SMT-BB521"><connects><connect gate="G$1" pin="+" pad="+"/>
<connect gate="G$1" pin="-" pad="-"/></connects><technologies><technology name=""/></technologies></device></devices></deviceset><deviceset name="L5050" prefix="U"><gates><gate name="G$1" symbol="L5050" x="0" y="0"/></gates><devices><device name="" package="L5050"><connects><connect gate="G$1" pin="1" pad="1"/>
<connect gate="G$1" pin="2" pad="2"/></connects><technologies><technology name=""/></technologies></device></devices></deviceset><deviceset name="LD2410C-P" prefix="U"><gates><gate name="G$1" symbol="LD2410C-P" x="0" y="0"/></gates><devices><device name="" package="LD2410C-P"><connects><connect gate="G$1" pin="TX" pad="TX"/>
<connect gate="G$1" pin="RX" pad="RX"/>
<connect gate="G$1" pin="OUT" pad="OUT"/>
<connect gate="G$1" pin="GND" pad="GND"/>
<connect gate="G$1" pin="VCC" pad="VCC"/></connects><technologies><technology name=""/></technologies></device></devices></deviceset><deviceset name="LED0805" prefix="U"><gates><gate name="G$1" symbol="LED0805" x="0" y="0"/></gates><devices><device name="" package="LED0805"><connects><connect gate="G$1" pin="A" pad="A"/>
<connect gate="G$1" pin="K" pad="K"/></connects><technologies><technology name=""/></technologies></device></devices></deviceset><deviceset name="R0805" prefix="U"><gates><gate name="G$1" symbol="R0805" x="0" y="0"/></gates><devices><device name="" package="R0805"><connects><connect gate="G$1" pin="1" pad="1"/>
<connect gate="G$1" pin="2" pad="2"/></connects><technologies><technology name=""/></technologies></device></devices></deviceset><deviceset name="SMA" prefix="U"><gates><gate name="G$1" symbol="SMA" x="0" y="0"/></gates><devices><device name="" package="SMA"><connects><connect gate="G$1" pin="A" pad="A"/>
<connect gate="G$1" pin="K" pad="K"/></connects><technologies><technology name=""/></technologies></device></devices></deviceset><deviceset name="SOP8" prefix="U"><gates><gate name="G$1" symbol="SOP8" x="0" y="0"/></gates><devices><device name="" package="SOP8"><connects><connect gate="G$1" pin="1" pad="1"/>
<connect gate="G$1" pin="2" pad="2"/>
<connect gate="G$1" pin="3" pad="3"/>
<connect gate="G$1" pin="4" pad="4"/>
<connect gate="G$1" pin="5" pad="5"/>
<connect gate="G$1" pin="6" pad="6"/>
<connect gate="G$1" pin="7" pad="7"/>
<connect gate="G$1" pin="8" pad="8"/>
<connect gate="G$1" pin="EP" pad="EP"/></connects><technologies><technology name=""/></technologies></device></devices></deviceset><deviceset name="SOT23" prefix="U"><gates><gate name="G$1" symbol="SOT23" x="0" y="0"/></gates><devices><device name="" package="SOT23"><connects><connect gate="G$1" pin="G" pad="G"/>
<connect gate="G$1" pin="S" pad="S"/>
<connect gate="G$1" pin="D" pad="D"/></connects><technologies><technology name=""/></technologies></device></devices></deviceset><deviceset name="SOT23-6" prefix="U"><gates><gate name="G$1" symbol="SOT23-6" x="0" y="0"/></gates><devices><device name="" package="SOT23-6"><connects><connect gate="G$1" pin="SW" pad="SW"/>
<connect gate="G$1" pin="GND" pad="GND"/>
<connect gate="G$1" pin="FB" pad="FB"/>
<connect gate="G$1" pin="EN" pad="EN"/>
<connect gate="G$1" pin="VIN" pad="VIN"/>
<connect gate="G$1" pin="NC" pad="NC"/></connects><technologies><technology name=""/></technologies></device></devices></deviceset><deviceset name="SW-TOGGLE-AT1D-2M3" prefix="U"><gates><gate name="G$1" symbol="SW-TOGGLE-AT1D-2M3" x="0" y="0"/></gates><devices><device name="" package="SW-TOGGLE-AT1D-2M3"><connects><connect gate="G$1" pin="1" pad="1"/>
<connect gate="G$1" pin="2" pad="2"/>
<connect gate="G$1" pin="3" pad="3"/></connects><technologies><technology name=""/></technologies></device></devices></deviceset><deviceset name="XIAO-THT-2X7" prefix="U"><gates><gate name="G$1" symbol="XIAO-THT-2X7" x="0" y="0"/></gates><devices><device name="" package="XIAO-THT-2X7"><connects><connect gate="G$1" pin="D0" pad="D0"/>
<connect gate="G$1" pin="D1" pad="D1"/>
<connect gate="G$1" pin="D2" pad="D2"/>
<connect gate="G$1" pin="D3" pad="D3"/>
<connect gate="G$1" pin="D4" pad="D4"/>
<connect gate="G$1" pin="D5" pad="D5"/>
<connect gate="G$1" pin="D6" pad="D6"/>
<connect gate="G$1" pin="5V" pad="5V"/>
<connect gate="G$1" pin="GND" pad="GND"/>
<connect gate="G$1" pin="3V3" pad="3V3"/>
<connect gate="G$1" pin="D10" pad="D10"/>
<connect gate="G$1" pin="D9" pad="D9"/>
<connect gate="G$1" pin="D8" pad="D8"/>
<connect gate="G$1" pin="D7" pad="D7"/></connects><technologies><technology name=""/></technologies></device></devices></deviceset></devicesets></library></libraries>
<attributes/>
<variantdefs/>
<classes><class number="0" name="default" width="0.2" drill="0.3"/></classes>
<parts>
<part name="U1" library="csi_node" deviceset="XIAO-THT-2X7" device="" value="XIAO ESP32-C6"/>
<part name="J2" library="csi_node" deviceset="HDR-1X2-254" device="" value="B+/B-"/>
<part name="J7" library="csi_node" deviceset="HDR-1X7-254" device="" value="EXP"/>
<part name="SW1" library="csi_node" deviceset="SW-TOGGLE-AT1D-2M3" device="" value="AT1D-2M3"/>
<part name="Q1" library="csi_node" deviceset="SOT23" device="" value="AO3401A"/>
<part name="R2" library="csi_node" deviceset="R0805" device="" value="100k"/>
<part name="F1" library="csi_node" deviceset="F1812" device="" value="PTC 1.1A"/>
<part name="C1" library="csi_node" deviceset="C1206" device="" value="22uF/10V"/>
<part name="R1" library="csi_node" deviceset="R0805" device="" value="4.7k"/>
<part name="D1" library="csi_node" deviceset="LED0805" device="" value="GREEN"/>
<part name="U2" library="csi_node" deviceset="SOP8" device="" value="TP4056"/>
<part name="C2" library="csi_node" deviceset="R0805" device="" value="10uF/10V"/>
<part name="R5" library="csi_node" deviceset="R0805" device="" value="2.0k"/>
<part name="R3" library="csi_node" deviceset="R0805" device="" value="1k"/>
<part name="D3" library="csi_node" deviceset="LED0805" device="" value="RED"/>
<part name="R4" library="csi_node" deviceset="R0805" device="" value="1k"/>
<part name="D4" library="csi_node" deviceset="LED0805" device="" value="YELLOW"/>
<part name="C3" library="csi_node" deviceset="C1206" device="" value="22uF/10V"/>
<part name="U3" library="csi_node" deviceset="SOT23-6" device="" value="MT3608"/>
<part name="R7" library="csi_node" deviceset="R0805" device="" value="10k"/>
<part name="R6" library="csi_node" deviceset="R0805" device="" value="75k"/>
<part name="L1" library="csi_node" deviceset="L5050" device="" value="22uH"/>
<part name="D5" library="csi_node" deviceset="SMA" device="" value="SS34"/>
<part name="C4" library="csi_node" deviceset="C1206" device="" value="22uF/10V"/>
<part name="R8" library="csi_node" deviceset="R0805" device="" value="100k"/>
<part name="R9" library="csi_node" deviceset="R0805" device="" value="100k"/>
<part name="BT1" library="csi_node" deviceset="HOLDER-18650-SMT-BB521" device="" value="18650 SMT"/>
<part name="J3" library="csi_node" deviceset="LD2410C-P" device="" value="LD2410C-P"/>
</parts>
<sheets><sheet><plain><text x="10" y="175" size="3.048" layer="97">CSI-NODE-PWR v3.0 - Wi-Fi CSI Node Power Carrier</text><text x="10" y="169" size="1.778" layer="97">XIAO ESP32-C6 + 18650 Li-ion (Samsung SDI, button top) + Coms BB521 SMT holder + AT1D-2M3 + U.FL antenna</text><text x="10" y="164" size="1.778" layer="97">Power path: BT1+ -&gt; F1(PTC) -&gt; Q1(P-MOS) -&gt; VSYS -&gt; J2 (B+/B-) -&gt; XIAO underside BAT pads.</text><text x="10" y="159" size="1.778" layer="97">NOTE: SW1 controls Q1 gate only. Keep SW1 ON while charging via USB-C. External antenna needs GPIO3=LOW and GPIO14=HIGH.</text></plain>
<instances>
<instance part="U1" gate="G$1" x="20" y="124.95"/>
<instance part="J2" gate="G$1" x="80" y="140.19"/>
<instance part="J7" gate="G$1" x="140" y="133.84"/>
<instance part="SW1" gate="G$1" x="200" y="138.92"/>
<instance part="Q1" gate="G$1" x="80" y="119.3"/>
<instance part="R2" gate="G$1" x="200" y="118.03"/>
<instance part="F1" gate="G$1" x="140" y="107.87"/>
<instance part="C1" gate="G$1" x="80" y="98.41"/>
<instance part="R1" gate="G$1" x="200" y="98.41"/>
<instance part="D1" gate="G$1" x="20" y="90.09"/>
<instance part="U2" gate="G$1" x="140" y="79.36"/>
<instance part="C2" gate="G$1" x="80" y="78.79"/>
<instance part="R5" gate="G$1" x="200" y="78.79"/>
<instance part="R3" gate="G$1" x="20" y="70.47"/>
<instance part="D3" gate="G$1" x="80" y="59.17"/>
<instance part="R4" gate="G$1" x="200" y="59.17"/>
<instance part="D4" gate="G$1" x="20" y="50.85"/>
<instance part="C3" gate="G$1" x="140" y="50.85"/>
<instance part="U3" gate="G$1" x="80" y="34.47"/>
<instance part="R7" gate="G$1" x="200" y="39.55"/>
<instance part="R6" gate="G$1" x="140" y="31.23"/>
<instance part="L1" gate="G$1" x="20" y="31.23"/>
<instance part="D5" gate="G$1" x="200" y="19.93"/>
<instance part="C4" gate="G$1" x="140" y="11.61"/>
<instance part="R8" gate="G$1" x="20" y="11.61"/>
<instance part="R9" gate="G$1" x="80" y="9.77"/>
<instance part="BT1" gate="G$1" x="200" y="0.31"/>
<instance part="J3" gate="G$1" x="140" y="-11.82"/>
</instances>
<busses/>
<nets>
<net name="VBAT+" class="0"><segment><pinref part="BT1" gate="G$1" pin="+"/><wire x1="197.46" y1="1.58" x2="189.84" y2="1.58" width="0.1524" layer="91"/><label x="190.06" y="2.18" size="1.27" layer="95"/></segment><segment><pinref part="F1" gate="G$1" pin="2"/><wire x1="137.46" y1="106.6" x2="129.84" y2="106.6" width="0.1524" layer="91"/><label x="130.06" y="107.2" size="1.27" layer="95"/></segment><segment><pinref part="U2" gate="G$1" pin="5"/><wire x1="137.46" y1="79.36" x2="129.84" y2="79.36" width="0.1524" layer="91"/><label x="130.06" y="79.96" size="1.27" layer="95"/></segment></net>
<net name="VBAT_F" class="0"><segment><pinref part="F1" gate="G$1" pin="1"/><wire x1="137.46" y1="109.14" x2="129.84" y2="109.14" width="0.1524" layer="91"/><label x="130.06" y="109.74" size="1.27" layer="95"/></segment><segment><pinref part="Q1" gate="G$1" pin="S"/><wire x1="77.46" y1="119.3" x2="69.84" y2="119.3" width="0.1524" layer="91"/><label x="70.06" y="119.9" size="1.27" layer="95"/></segment><segment><pinref part="R2" gate="G$1" pin="1"/><wire x1="197.46" y1="119.3" x2="189.84" y2="119.3" width="0.1524" layer="91"/><label x="190.06" y="119.9" size="1.27" layer="95"/></segment></net>
<net name="GATE" class="0"><segment><pinref part="R2" gate="G$1" pin="2"/><wire x1="197.46" y1="116.76" x2="189.84" y2="116.76" width="0.1524" layer="91"/><label x="190.06" y="117.36" size="1.27" layer="95"/></segment><segment><pinref part="Q1" gate="G$1" pin="G"/><wire x1="77.46" y1="121.84" x2="69.84" y2="121.84" width="0.1524" layer="91"/><label x="70.06" y="122.44" size="1.27" layer="95"/></segment><segment><pinref part="SW1" gate="G$1" pin="2"/><wire x1="197.46" y1="138.92" x2="189.84" y2="138.92" width="0.1524" layer="91"/><label x="190.06" y="139.52" size="1.27" layer="95"/></segment></net>
<net name="VSYS" class="0"><segment><pinref part="Q1" gate="G$1" pin="D"/><wire x1="77.46" y1="116.76" x2="69.84" y2="116.76" width="0.1524" layer="91"/><label x="70.06" y="117.36" size="1.27" layer="95"/></segment><segment><pinref part="C1" gate="G$1" pin="2"/><wire x1="77.46" y1="97.14" x2="69.84" y2="97.14" width="0.1524" layer="91"/><label x="70.06" y="97.74" size="1.27" layer="95"/></segment><segment><pinref part="J2" gate="G$1" pin="1"/><wire x1="77.46" y1="141.46" x2="69.84" y2="141.46" width="0.1524" layer="91"/><label x="70.06" y="142.06" size="1.27" layer="95"/></segment><segment><pinref part="R8" gate="G$1" pin="1"/><wire x1="17.46" y1="12.88" x2="9.84" y2="12.88" width="0.1524" layer="91"/><label x="10.06" y="13.48" size="1.27" layer="95"/></segment><segment><pinref part="C3" gate="G$1" pin="2"/><wire x1="137.46" y1="49.58" x2="129.84" y2="49.58" width="0.1524" layer="91"/><label x="130.06" y="50.18" size="1.27" layer="95"/></segment><segment><pinref part="U3" gate="G$1" pin="VIN"/><wire x1="77.46" y1="30.66" x2="69.84" y2="30.66" width="0.1524" layer="91"/><label x="70.06" y="31.26" size="1.27" layer="95"/></segment><segment><pinref part="U3" gate="G$1" pin="EN"/><wire x1="77.46" y1="33.2" x2="69.84" y2="33.2" width="0.1524" layer="91"/><label x="70.06" y="33.8" size="1.27" layer="95"/></segment><segment><pinref part="L1" gate="G$1" pin="2"/><wire x1="17.46" y1="29.96" x2="9.84" y2="29.96" width="0.1524" layer="91"/><label x="10.06" y="30.56" size="1.27" layer="95"/></segment><segment><pinref part="R1" gate="G$1" pin="1"/><wire x1="197.46" y1="99.68" x2="189.84" y2="99.68" width="0.1524" layer="91"/><label x="190.06" y="100.28" size="1.27" layer="95"/></segment></net>
<net name="LED_A" class="0"><segment><pinref part="R1" gate="G$1" pin="2"/><wire x1="197.46" y1="97.14" x2="189.84" y2="97.14" width="0.1524" layer="91"/><label x="190.06" y="97.74" size="1.27" layer="95"/></segment><segment><pinref part="D1" gate="G$1" pin="A"/><wire x1="17.46" y1="91.36" x2="9.84" y2="91.36" width="0.1524" layer="91"/><label x="10.06" y="91.96" size="1.27" layer="95"/></segment></net>
<net name="SW" class="0"><segment><pinref part="U3" gate="G$1" pin="SW"/><wire x1="77.46" y1="40.82" x2="69.84" y2="40.82" width="0.1524" layer="91"/><label x="70.06" y="41.42" size="1.27" layer="95"/></segment><segment><pinref part="L1" gate="G$1" pin="1"/><wire x1="17.46" y1="32.5" x2="9.84" y2="32.5" width="0.1524" layer="91"/><label x="10.06" y="33.1" size="1.27" layer="95"/></segment><segment><pinref part="D5" gate="G$1" pin="A"/><wire x1="197.46" y1="21.2" x2="189.84" y2="21.2" width="0.1524" layer="91"/><label x="190.06" y="21.8" size="1.27" layer="95"/></segment></net>
<net name="5V0" class="0"><segment><pinref part="D5" gate="G$1" pin="K"/><wire x1="197.46" y1="18.66" x2="189.84" y2="18.66" width="0.1524" layer="91"/><label x="190.06" y="19.26" size="1.27" layer="95"/></segment><segment><pinref part="C4" gate="G$1" pin="1"/><wire x1="137.46" y1="12.88" x2="129.84" y2="12.88" width="0.1524" layer="91"/><label x="130.06" y="13.48" size="1.27" layer="95"/></segment><segment><pinref part="R6" gate="G$1" pin="2"/><wire x1="137.46" y1="29.96" x2="129.84" y2="29.96" width="0.1524" layer="91"/><label x="130.06" y="30.56" size="1.27" layer="95"/></segment><segment><pinref part="J3" gate="G$1" pin="VCC"/><wire x1="137.46" y1="-16.9" x2="129.84" y2="-16.9" width="0.1524" layer="91"/><label x="130.06" y="-16.3" size="1.27" layer="95"/></segment><segment><pinref part="J7" gate="G$1" pin="7"/><wire x1="137.46" y1="126.22" x2="129.84" y2="126.22" width="0.1524" layer="91"/><label x="130.06" y="126.82" size="1.27" layer="95"/></segment></net>
<net name="FB" class="0"><segment><pinref part="U3" gate="G$1" pin="FB"/><wire x1="77.46" y1="35.74" x2="69.84" y2="35.74" width="0.1524" layer="91"/><label x="70.06" y="36.34" size="1.27" layer="95"/></segment><segment><pinref part="R6" gate="G$1" pin="1"/><wire x1="137.46" y1="32.5" x2="129.84" y2="32.5" width="0.1524" layer="91"/><label x="130.06" y="33.1" size="1.27" layer="95"/></segment><segment><pinref part="R7" gate="G$1" pin="1"/><wire x1="197.46" y1="40.82" x2="189.84" y2="40.82" width="0.1524" layer="91"/><label x="190.06" y="41.42" size="1.27" layer="95"/></segment></net>
<net name="SENSE" class="0"><segment><pinref part="R8" gate="G$1" pin="2"/><wire x1="17.46" y1="10.34" x2="9.84" y2="10.34" width="0.1524" layer="91"/><label x="10.06" y="10.94" size="1.27" layer="95"/></segment><segment><pinref part="R9" gate="G$1" pin="1"/><wire x1="77.46" y1="11.04" x2="69.84" y2="11.04" width="0.1524" layer="91"/><label x="70.06" y="11.64" size="1.27" layer="95"/></segment><segment><pinref part="U1" gate="G$1" pin="D0"/><wire x1="17.46" y1="141.46" x2="9.84" y2="141.46" width="0.1524" layer="91"/><label x="10.06" y="142.06" size="1.27" layer="95"/></segment></net>
<net name="VBUS" class="0"><segment><pinref part="U1" gate="G$1" pin="5V"/><wire x1="17.46" y1="123.68" x2="9.84" y2="123.68" width="0.1524" layer="91"/><label x="10.06" y="124.28" size="1.27" layer="95"/></segment><segment><pinref part="U2" gate="G$1" pin="4"/><wire x1="137.46" y1="81.9" x2="129.84" y2="81.9" width="0.1524" layer="91"/><label x="130.06" y="82.5" size="1.27" layer="95"/></segment><segment><pinref part="U2" gate="G$1" pin="8"/><wire x1="137.46" y1="71.74" x2="129.84" y2="71.74" width="0.1524" layer="91"/><label x="130.06" y="72.34" size="1.27" layer="95"/></segment><segment><pinref part="C2" gate="G$1" pin="1"/><wire x1="77.46" y1="80.06" x2="69.84" y2="80.06" width="0.1524" layer="91"/><label x="70.06" y="80.66" size="1.27" layer="95"/></segment><segment><pinref part="R3" gate="G$1" pin="1"/><wire x1="17.46" y1="71.74" x2="9.84" y2="71.74" width="0.1524" layer="91"/><label x="10.06" y="72.34" size="1.27" layer="95"/></segment><segment><pinref part="R4" gate="G$1" pin="1"/><wire x1="197.46" y1="60.44" x2="189.84" y2="60.44" width="0.1524" layer="91"/><label x="190.06" y="61.04" size="1.27" layer="95"/></segment></net>
<net name="PROG" class="0"><segment><pinref part="U2" gate="G$1" pin="2"/><wire x1="137.46" y1="86.98" x2="129.84" y2="86.98" width="0.1524" layer="91"/><label x="130.06" y="87.58" size="1.27" layer="95"/></segment><segment><pinref part="R5" gate="G$1" pin="2"/><wire x1="197.46" y1="77.52" x2="189.84" y2="77.52" width="0.1524" layer="91"/><label x="190.06" y="78.12" size="1.27" layer="95"/></segment></net>
<net name="CHRG" class="0"><segment><pinref part="U2" gate="G$1" pin="7"/><wire x1="137.46" y1="74.28" x2="129.84" y2="74.28" width="0.1524" layer="91"/><label x="130.06" y="74.88" size="1.27" layer="95"/></segment><segment><pinref part="D3" gate="G$1" pin="K"/><wire x1="77.46" y1="57.9" x2="69.84" y2="57.9" width="0.1524" layer="91"/><label x="70.06" y="58.5" size="1.27" layer="95"/></segment></net>
<net name="LED_C" class="0"><segment><pinref part="R3" gate="G$1" pin="2"/><wire x1="17.46" y1="69.2" x2="9.84" y2="69.2" width="0.1524" layer="91"/><label x="10.06" y="69.8" size="1.27" layer="95"/></segment><segment><pinref part="D3" gate="G$1" pin="A"/><wire x1="77.46" y1="60.44" x2="69.84" y2="60.44" width="0.1524" layer="91"/><label x="70.06" y="61.04" size="1.27" layer="95"/></segment></net>
<net name="STDBY" class="0"><segment><pinref part="U2" gate="G$1" pin="6"/><wire x1="137.46" y1="76.82" x2="129.84" y2="76.82" width="0.1524" layer="91"/><label x="130.06" y="77.42" size="1.27" layer="95"/></segment><segment><pinref part="D4" gate="G$1" pin="K"/><wire x1="17.46" y1="49.58" x2="9.84" y2="49.58" width="0.1524" layer="91"/><label x="10.06" y="50.18" size="1.27" layer="95"/></segment></net>
<net name="LED_S" class="0"><segment><pinref part="R4" gate="G$1" pin="2"/><wire x1="197.46" y1="57.9" x2="189.84" y2="57.9" width="0.1524" layer="91"/><label x="190.06" y="58.5" size="1.27" layer="95"/></segment><segment><pinref part="D4" gate="G$1" pin="A"/><wire x1="17.46" y1="52.12" x2="9.84" y2="52.12" width="0.1524" layer="91"/><label x="10.06" y="52.72" size="1.27" layer="95"/></segment></net>
<net name="RTX" class="0"><segment><pinref part="J3" gate="G$1" pin="TX"/><wire x1="137.46" y1="-6.74" x2="129.84" y2="-6.74" width="0.1524" layer="91"/><label x="130.06" y="-6.14" size="1.27" layer="95"/></segment><segment><pinref part="U1" gate="G$1" pin="D7"/><wire x1="17.46" y1="108.44" x2="9.84" y2="108.44" width="0.1524" layer="91"/><label x="10.06" y="109.04" size="1.27" layer="95"/></segment></net>
<net name="RRX" class="0"><segment><pinref part="J3" gate="G$1" pin="RX"/><wire x1="137.46" y1="-9.28" x2="129.84" y2="-9.28" width="0.1524" layer="91"/><label x="130.06" y="-8.68" size="1.27" layer="95"/></segment><segment><pinref part="U1" gate="G$1" pin="D6"/><wire x1="17.46" y1="126.22" x2="9.84" y2="126.22" width="0.1524" layer="91"/><label x="10.06" y="126.82" size="1.27" layer="95"/></segment></net>
<net name="ROUT" class="0"><segment><pinref part="J3" gate="G$1" pin="OUT"/><wire x1="137.46" y1="-11.82" x2="129.84" y2="-11.82" width="0.1524" layer="91"/><label x="130.06" y="-11.22" size="1.27" layer="95"/></segment><segment><pinref part="U1" gate="G$1" pin="D3"/><wire x1="17.46" y1="133.84" x2="9.84" y2="133.84" width="0.1524" layer="91"/><label x="10.06" y="134.44" size="1.27" layer="95"/></segment></net>
<net name="3V3" class="0"><segment><pinref part="U1" gate="G$1" pin="3V3"/><wire x1="17.46" y1="118.6" x2="9.84" y2="118.6" width="0.1524" layer="91"/><label x="10.06" y="119.2" size="1.27" layer="95"/></segment><segment><pinref part="J7" gate="G$1" pin="1"/><wire x1="137.46" y1="141.46" x2="129.84" y2="141.46" width="0.1524" layer="91"/><label x="130.06" y="142.06" size="1.27" layer="95"/></segment></net>
<net name="PIR" class="0"><segment><pinref part="U1" gate="G$1" pin="D1"/><wire x1="17.46" y1="138.92" x2="9.84" y2="138.92" width="0.1524" layer="91"/><label x="10.06" y="139.52" size="1.27" layer="95"/></segment><segment><pinref part="J7" gate="G$1" pin="2"/><wire x1="137.46" y1="138.92" x2="129.84" y2="138.92" width="0.1524" layer="91"/><label x="130.06" y="139.52" size="1.27" layer="95"/></segment></net>
<net name="BUZ" class="0"><segment><pinref part="U1" gate="G$1" pin="D2"/><wire x1="17.46" y1="136.38" x2="9.84" y2="136.38" width="0.1524" layer="91"/><label x="10.06" y="136.98" size="1.27" layer="95"/></segment><segment><pinref part="J7" gate="G$1" pin="3"/><wire x1="137.46" y1="136.38" x2="129.84" y2="136.38" width="0.1524" layer="91"/><label x="130.06" y="136.98" size="1.27" layer="95"/></segment></net>
<net name="SDA" class="0"><segment><pinref part="U1" gate="G$1" pin="D4"/><wire x1="17.46" y1="131.3" x2="9.84" y2="131.3" width="0.1524" layer="91"/><label x="10.06" y="131.9" size="1.27" layer="95"/></segment><segment><pinref part="J7" gate="G$1" pin="5"/><wire x1="137.46" y1="131.3" x2="129.84" y2="131.3" width="0.1524" layer="91"/><label x="130.06" y="131.9" size="1.27" layer="95"/></segment></net>
<net name="SCL" class="0"><segment><pinref part="U1" gate="G$1" pin="D5"/><wire x1="17.46" y1="128.76" x2="9.84" y2="128.76" width="0.1524" layer="91"/><label x="10.06" y="129.36" size="1.27" layer="95"/></segment><segment><pinref part="J7" gate="G$1" pin="6"/><wire x1="137.46" y1="128.76" x2="129.84" y2="128.76" width="0.1524" layer="91"/><label x="130.06" y="129.36" size="1.27" layer="95"/></segment></net>
<net name="GND" class="0"><segment><pinref part="BT1" gate="G$1" pin="-"/><wire x1="197.46" y1="-0.96" x2="189.84" y2="-0.96" width="0.1524" layer="91"/><label x="190.06" y="-0.36" size="1.27" layer="95"/></segment><segment><pinref part="C1" gate="G$1" pin="1"/><wire x1="77.46" y1="99.68" x2="69.84" y2="99.68" width="0.1524" layer="91"/><label x="70.06" y="100.28" size="1.27" layer="95"/></segment><segment><pinref part="D1" gate="G$1" pin="K"/><wire x1="17.46" y1="88.82" x2="9.84" y2="88.82" width="0.1524" layer="91"/><label x="10.06" y="89.42" size="1.27" layer="95"/></segment><segment><pinref part="SW1" gate="G$1" pin="1"/><wire x1="197.46" y1="141.46" x2="189.84" y2="141.46" width="0.1524" layer="91"/><label x="190.06" y="142.06" size="1.27" layer="95"/></segment><segment><pinref part="J2" gate="G$1" pin="2"/><wire x1="77.46" y1="138.92" x2="69.84" y2="138.92" width="0.1524" layer="91"/><label x="70.06" y="139.52" size="1.27" layer="95"/></segment><segment><pinref part="U1" gate="G$1" pin="GND"/><wire x1="17.46" y1="121.14" x2="9.84" y2="121.14" width="0.1524" layer="91"/><label x="10.06" y="121.74" size="1.27" layer="95"/></segment><segment><pinref part="U2" gate="G$1" pin="1"/><wire x1="137.46" y1="89.52" x2="129.84" y2="89.52" width="0.1524" layer="91"/><label x="130.06" y="90.12" size="1.27" layer="95"/></segment><segment><pinref part="U2" gate="G$1" pin="3"/><wire x1="137.46" y1="84.44" x2="129.84" y2="84.44" width="0.1524" layer="91"/><label x="130.06" y="85.04" size="1.27" layer="95"/></segment><segment><pinref part="U2" gate="G$1" pin="EP"/><wire x1="137.46" y1="69.2" x2="129.84" y2="69.2" width="0.1524" layer="91"/><label x="130.06" y="69.8" size="1.27" layer="95"/></segment><segment><pinref part="C2" gate="G$1" pin="2"/><wire x1="77.46" y1="77.52" x2="69.84" y2="77.52" width="0.1524" layer="91"/><label x="70.06" y="78.12" size="1.27" layer="95"/></segment><segment><pinref part="R5" gate="G$1" pin="1"/><wire x1="197.46" y1="80.06" x2="189.84" y2="80.06" width="0.1524" layer="91"/><label x="190.06" y="80.66" size="1.27" layer="95"/></segment><segment><pinref part="U3" gate="G$1" pin="GND"/><wire x1="77.46" y1="38.28" x2="69.84" y2="38.28" width="0.1524" layer="91"/><label x="70.06" y="38.88" size="1.27" layer="95"/></segment><segment><pinref part="C3" gate="G$1" pin="1"/><wire x1="137.46" y1="52.12" x2="129.84" y2="52.12" width="0.1524" layer="91"/><label x="130.06" y="52.72" size="1.27" layer="95"/></segment><segment><pinref part="C4" gate="G$1" pin="2"/><wire x1="137.46" y1="10.34" x2="129.84" y2="10.34" width="0.1524" layer="91"/><label x="130.06" y="10.94" size="1.27" layer="95"/></segment><segment><pinref part="R7" gate="G$1" pin="2"/><wire x1="197.46" y1="38.28" x2="189.84" y2="38.28" width="0.1524" layer="91"/><label x="190.06" y="38.88" size="1.27" layer="95"/></segment><segment><pinref part="R9" gate="G$1" pin="2"/><wire x1="77.46" y1="8.5" x2="69.84" y2="8.5" width="0.1524" layer="91"/><label x="70.06" y="9.1" size="1.27" layer="95"/></segment><segment><pinref part="J3" gate="G$1" pin="GND"/><wire x1="137.46" y1="-14.36" x2="129.84" y2="-14.36" width="0.1524" layer="91"/><label x="130.06" y="-13.76" size="1.27" layer="95"/></segment><segment><pinref part="J7" gate="G$1" pin="4"/><wire x1="137.46" y1="133.84" x2="129.84" y2="133.84" width="0.1524" layer="91"/><label x="130.06" y="134.44" size="1.27" layer="95"/></segment></net>
</nets>
</sheet></sheets>
</schematic>
</drawing>
</eagle>
